import numpy as np
import cv2
import torch
import comfy.utils

class ShinyRAW:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                # Dehaze parameters
                "dehaze_strength": ("FLOAT", {"default": 30.0, "min": -100.0, "max": 100.0, "step": 1.0, "display": "slider"}),
                "enable_dehaze": ("BOOLEAN", {"default": True}),
                # Sharpening parameters
                "sharpen_amount": ("FLOAT", {"default": 50.0, "min": 0.0, "max": 150.0, "step": 1.0, "display": "slider"}),
                "sharpen_radius": ("FLOAT", {"default": 1.0, "min": 0.5, "max": 5.5, "step": 0.1, "display": "slider"}),
                "sharpen_detail": ("FLOAT", {"default": 50.0, "min": 0.0, "max": 100.0, "step": 1.0, "display": "slider"}),
                "sharpen_masking": ("FLOAT", {"default": 50.0, "min": 0.0, "max": 100.0, "step": 1.0, "display": "slider"}),
                "enable_sharpening": ("BOOLEAN", {"default": True}),
                # Clarity parameters
                "clarity_strength": ("FLOAT", {"default": 30.0, "min": -100.0, "max": 100.0, "step": 1.0, "display": "slider"}),
                "clarity_radius": ("FLOAT", {"default": 30.0, "min": 1.0, "max": 100.0, "step": 1.0, "display": "slider"}),
                "enable_clarity": ("BOOLEAN", {"default": False}),
                # Texture parameters
                "texture_strength": ("FLOAT", {"default": 30.0, "min": -100.0, "max": 100.0, "step": 1.0, "display": "slider"}),
                "texture_radius": ("FLOAT", {"default": 5.0, "min": 1.0, "max": 20.0, "step": 0.5, "display": "slider"}),
                "enable_texture": ("BOOLEAN", {"default": False}),
                # Output parameters
                "output_medium": (["screen", "glossy", "matte"], {"default": "screen"}),
                # Processing order: 1. Dehaze, 2. Clarity, 3. Texture, 4. Sharpen
                "processing_order": (["DCTS", "DTCS", "DTSC", "CDTS", "TDCS"], {"default": "DCTS"}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "apply_raw_processing"
    CATEGORY = "ShinyTools"

    def apply_raw_processing(self, image, dehaze_strength, enable_dehaze, 
                            sharpen_amount, sharpen_radius, sharpen_detail, sharpen_masking, 
                            enable_sharpening, clarity_strength, clarity_radius, enable_clarity,
                            texture_strength, texture_radius, enable_texture, 
                            output_medium, processing_order):
        # Convert from torch tensor to numpy array
        img = 255. * image.cpu().numpy()
        
        batch_size, height, width, channels = img.shape
        result = []
        
        for b in range(batch_size):
            # Process each image in the batch
            img_processed = img[b].astype(np.uint8).copy()
            
            # Process according to the specified order
            for step in processing_order:
                if step == 'D' and enable_dehaze:
                    # Normalize dehaze_strength to 0-1 range
                    norm_strength = (dehaze_strength + 100) / 200.0
                    img_processed = self.apply_dehaze(img_processed, norm_strength)
                elif step == 'C' and enable_clarity:
                    img_processed = self.apply_clarity(img_processed, clarity_strength, clarity_radius)
                elif step == 'T' and enable_texture:
                    img_processed = self.apply_texture(img_processed, texture_strength, texture_radius)
                elif step == 'S' and enable_sharpening:
                    img_processed = self.apply_sharpening(img_processed, 
                                                         sharpen_amount, 
                                                         sharpen_radius, 
                                                         sharpen_detail, 
                                                         sharpen_masking, 
                                                         output_medium)
            
            result.append(img_processed)
        
        # Convert back to torch tensor
        result_tensor = torch.from_numpy(np.array(result).astype(np.float32) / 255.0)
        return (result_tensor,)

    def apply_dehaze(self, image, strength):
        """
        Applies the dehaze effect similar to Camera Raw's dehaze tool
        
        Args:
            image: RGB image as numpy array (0-255)
            strength: Dehaze strength (0-1), where 0.5 is neutral, <0.5 adds haze, >0.5 removes haze
        
        Returns:
            Dehazed image
        """
        # Convert to YCrCb
        ycrcb = cv2.cvtColor(image, cv2.COLOR_RGB2YCrCb)
        Y, Cr, Cb = cv2.split(ycrcb)
        
        # Calculate dark channel prior (minimum of RGB channels)
        dark = np.min(image, axis=2)
        
        # Apply morphological operation to get local minimum
        kernel_size = max(3, int(min(image.shape[0], image.shape[1]) * 0.03))
        kernel_size = kernel_size if kernel_size % 2 == 1 else kernel_size + 1  # Ensure odd kernel size
        dark = cv2.erode(dark, np.ones((kernel_size, kernel_size), np.uint8))
        
        # Estimate atmospheric light (brightest 0.1% in the dark channel)
        flat_dark = dark.flatten()
        flat_dark.sort()
        atm_idx = int(len(flat_dark) * 0.999)
        atmospheric = flat_dark[atm_idx]
        
        # Compute transmission map
        transmission = 1 - (strength * 2 - 1) * (dark / atmospheric)
        
        # Apply guided filter to refine the transmission map
        transmission = self.guided_filter(Y.astype(np.float32)/255.0, 
                                         transmission.astype(np.float32), 
                                         60, 1e-6)
        
        # Ensure transmission is in valid range
        transmission = np.clip(transmission, 0.1, 1.0)
        
        # Recover the scene radiance
        Y_corrected = np.empty_like(Y, dtype=np.float32)
        Y_float = Y.astype(np.float32)
        
        # Apply dehaze formula for each pixel
        Y_corrected = (Y_float - atmospheric) / transmission + atmospheric
        
        # Adjust color based on luminance change for more natural appearance
        strength_factor = (strength - 0.5) * 2  # -1 to 1 range
        color_adjust = strength_factor * (Y_corrected - Y_float) * 0.3
        
        Cr_corrected = np.clip(Cr.astype(np.float32) + color_adjust, 0, 255)
        Cb_corrected = np.clip(Cb.astype(np.float32) + color_adjust, 0, 255)
        
        # Merge channels and convert back to RGB
        result = cv2.merge([Y_corrected.astype(np.uint8), 
                           Cr_corrected.astype(np.uint8), 
                           Cb_corrected.astype(np.uint8)])
        
        return cv2.cvtColor(result, cv2.COLOR_YCrCb2RGB)
    
    def apply_clarity(self, image, strength, radius):
        """
        Applies midtone contrast enhancement similar to Photoshop's Clarity filter
        
        Args:
            image: RGB image as numpy array (0-255)
            strength: Clarity strength (-100 to 100)
            radius: Spatial radius of the effect (1-100)
            
        Returns:
            Image with enhanced midtone contrast
        """
        # Convert to LAB color space to isolate luminance
        lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)
        
        # Convert to float for processing
        l_float = l_channel.astype(np.float32)
        
        # 1. Multi-scale decomposition
        # Apply bilateral filtering at different scales
        large_scale = cv2.bilateralFilter(l_float, -1, radius*2, radius)
        medium_scale = cv2.bilateralFilter(l_float, -1, radius, max(1, radius//2))
        
        # Extract medium frequency details (affected by clarity)
        details = l_float - medium_scale
        
        # 2. Create midtone mask (enhances effect in midtones, reduces in shadows/highlights)
        # Focus on 50-200 luminance range (out of 0-255)
        midtone_mask = np.clip((l_float - 50) * (200 - l_float) / 7500.0, 0, 1)
        
        # 3. Create edge mask for preserving edges
        gx = cv2.Sobel(l_float, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(l_float, cv2.CV_32F, 0, 1, ksize=3)
        gradient_mag = cv2.magnitude(gx, gy)
        edge_mask = 1 - np.tanh(gradient_mag / 10)
        
        # 4. Adaptive contrast enhancement with non-linear strength response
        clarity_factor = strength / 100.0  # -1.0 to 1.0
        
        # Apply non-linear strength curve for more natural response
        if clarity_factor >= 0:
            clarity_factor = np.power(clarity_factor, 0.75)  # Soften positive effect
        else:
            clarity_factor = -np.power(-clarity_factor, 0.75)  # Soften negative effect
        
        # Apply clarity effect with all components
        enhanced = l_float + clarity_factor * (details * midtone_mask * edge_mask) - 0.2 * clarity_factor * (large_scale - l_float)
        
        # 5. Ensure values are in valid range
        l_enhanced = np.clip(enhanced, 0, 255).astype(np.uint8)
        
        # 6. Merge back with original a/b channels
        result_lab = cv2.merge([l_enhanced, a_channel, b_channel])
        
        # 7. Convert back to RGB
        result_rgb = cv2.cvtColor(result_lab, cv2.COLOR_LAB2RGB)
        
        # 8. Apply saturation compensation based on clarity strength
        # Convert to HSV for saturation adjustment
        hsv = cv2.cvtColor(result_rgb, cv2.COLOR_RGB2HSV)
        h, s, v = cv2.split(hsv)
        
        # Increase saturation slightly for positive clarity, decrease for negative
        saturation_factor = 1.0 + 0.2 * (clarity_factor)
        s_adjusted = np.clip(s.astype(np.float32) * saturation_factor, 0, 255).astype(np.uint8)
        
        # Merge channels and convert back to RGB
        hsv_adjusted = cv2.merge([h, s_adjusted, v])
        result_final = cv2.cvtColor(hsv_adjusted, cv2.COLOR_HSV2RGB)
        
        return result_final
    
    def apply_texture(self, image, strength, radius):
        """
        Applies high-frequency detail enhancement similar to Camera Raw's Texture tool
        
        Args:
            image: RGB image as numpy array (0-255)
            strength: Texture strength (-100 to 100)
            radius: Size of details to enhance (1-20)
            
        Returns:
            Image with enhanced texture details
        """
        # Convert radius to appropriate scale for high-pass filtering
        radius = max(1, int(radius))
        if radius % 2 == 0:
            radius += 1  # Ensure odd radius
            
        # Convert to LAB color space to operate on luminance
        lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)
        
        # Convert to float for processing
        l_float = l_channel.astype(np.float32)
        
        # Step 1: High-pass filtering to isolate fine texture details
        # Use Gaussian blur at small radius
        l_blur = cv2.GaussianBlur(l_float, (radius, radius), 0)
        high_pass = l_float - l_blur
        
        # Step 2: Local contrast maximization with adaptive scaling
        # Normalize strength to appropriate range
        texture_factor = strength / 100.0  # -1.0 to 1.0
        
        # Create a local variance mask to focus on areas with actual texture
        # Using a larger radius for variance calculation
        variance_radius = radius * 2 + 1
        local_mean = cv2.GaussianBlur(l_float, (variance_radius, variance_radius), 0)
        local_variance = cv2.GaussianBlur(l_float**2, (variance_radius, variance_radius), 0) - local_mean**2
        local_std = np.sqrt(np.maximum(local_variance, 0)) + 1e-5  # Avoid division by zero
        
        # Normalize high pass by local standard deviation for adaptive contrast
        normalized_high_pass = high_pass / local_std
        
        # Step 3: Apply texture effect with non-linear blending
        # For positive values: enhance texture
        # For negative values: reduce texture
        enhanced_texture = l_float + normalized_high_pass * texture_factor * 20  # Scaling factor for visibility
        
        # Non-linear blending using overlay-like formula
        if texture_factor >= 0:
            # Overlay blending for positive values to enhance texture contrast
            mask = l_float < 128
            result_l = np.zeros_like(l_float)
            # Overlay formula: highlights get lighter, shadows get darker
            result_l[mask] = 2 * l_float[mask] * enhanced_texture[mask] / 255.0
            result_l[~mask] = 255 - 2 * (255 - l_float[~mask]) * (255 - enhanced_texture[~mask]) / 255.0
        else:
            # For negative values, directly blend to reduce texture
            result_l = enhanced_texture
        
        # Ensure values are in valid range
        result_l = np.clip(result_l, 0, 255).astype(np.uint8)
        
        # Merge back with original a/b channels
        result_lab = cv2.merge([result_l, a_channel, b_channel])
        
        # Convert back to RGB
        return cv2.cvtColor(result_lab, cv2.COLOR_LAB2RGB)
    
    def guided_filter(self, guide, src, radius, eps):
        """
        Edge-preserving guided filter implementation
        
        Args:
            guide: Guidance image (1 channel)
            src: Source image to be filtered (1 channel)
            radius: Filter radius
            eps: Regularization parameter
            
        Returns:
            Filtered image
        """
        # Direct implementation of guided filter instead of using cv2.ximgproc
        radius = int(radius)
        
        # Mean filter
        mean_guide = cv2.boxFilter(guide, -1, (radius, radius), normalize=True)
        mean_src = cv2.boxFilter(src, -1, (radius, radius), normalize=True)
        mean_guide_src = cv2.boxFilter(guide * src, -1, (radius, radius), normalize=True)
        
        # Variance and covariance
        var_guide = cv2.boxFilter(guide * guide, -1, (radius, radius), normalize=True) - mean_guide * mean_guide
        cov_guide_src = mean_guide_src - mean_guide * mean_src
        
        # Linear coefficients
        a = cov_guide_src / (var_guide + eps)
        b = mean_src - a * mean_guide
        
        # Mean of linear coefficients
        mean_a = cv2.boxFilter(a, -1, (radius, radius), normalize=True)
        mean_b = cv2.boxFilter(b, -1, (radius, radius), normalize=True)
        
        # Final output
        return mean_a * guide + mean_b
    
    def apply_sharpening(self, image, amount, radius, detail, masking, medium):
        """
        Applies advanced sharpening similar to Camera Raw's sharpening tool
        
        Args:
            image: RGB image as numpy array (0-255)
            amount: Sharpening amount (0-150)
            radius: Sharpening radius (0.5-5.5)
            detail: Detail preservation (0-100)
            masking: Edge masking amount (0-100)
            medium: Output medium (screen, glossy, matte)
            
        Returns:
            Sharpened image
        """
        # Convert mathematical parameters based on sliders
        amount_factor = 0.01 * amount
        
        # Convert to LAB color space to operate on luminance channel
        lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
        L, a, b = cv2.split(lab)
        
        # Create multi-scale sharpening
        L_float = L.astype(np.float32)
        
        # Create the detail mask (preserves details based on the detail slider)
        detail_factor = 1 - 0.9 ** (detail / 10)
        
        # Create edge mask for masking slider
        if masking > 0:
            # Calculate gradient magnitude
            gx = cv2.Sobel(L_float, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(L_float, cv2.CV_32F, 0, 1, ksize=3)
            gradient_mag = cv2.magnitude(gx, gy)
            
            # Create sigmoid mask based on gradient magnitude
            k = 0.1 + 0.09 * masking  # Sensitivity parameter 
            threshold = np.percentile(gradient_mag, 70)  # Adaptive threshold
            
            edge_mask = 1 / (1 + np.exp(-k * (gradient_mag - threshold)))
            edge_mask = np.clip(edge_mask, 0, 1)
        else:
            edge_mask = np.ones_like(L_float)
        
        # Multi-scale sharpening using Unsharp Mask at different scales
        scales = [0.5, 1.5, 3.0]
        weights = [0.25, 0.5, 0.25]  # Base weights
        
        # Adjust weights based on detail slider
        weights[0] *= (1 - detail_factor)
        weights[2] *= (1 - detail_factor)
        weights[1] *= detail_factor
        
        # Apply multi-scale sharpening
        L_sharp = L_float.copy()
        
        for scale, weight in zip(scales, weights):
            sigma = radius * scale
            if sigma > 0:
                L_blur = cv2.GaussianBlur(L_float, (0, 0), sigma)
                L_diff = L_float - L_blur
                L_sharp += weight * amount_factor * L_diff * edge_mask
        
        # Medium-specific adjustments
        medium_factors = {'screen': 1.0, 'glossy': 1.2, 'matte': 0.8}
        medium_factor = medium_factors.get(medium, 1.0)
        
        # Apply medium factor
        L_sharp = L_float + (L_sharp - L_float) * medium_factor
        
        # Ensure L channel is in valid range
        L_sharp = np.clip(L_sharp, 0, 255).astype(np.uint8)
        
        # Merge channels and convert back to RGB
        sharpened_lab = cv2.merge([L_sharp, a, b])
        sharpened = cv2.cvtColor(sharpened_lab, cv2.COLOR_LAB2RGB)
        
        return sharpened 