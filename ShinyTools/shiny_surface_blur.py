import numpy as np
import cv2
import torch
import comfy.utils
from concurrent.futures import ThreadPoolExecutor
import time

class ShinySurfaceBlur:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "radius": ("INT", {"default": 10, "min": 1, "max": 100, "step": 1, "display": "slider"}),
                "threshold": ("INT", {"default": 15, "min": 0, "max": 255, "step": 1, "display": "slider"}),
                "softness": ("FLOAT", {"default": 0.0, "min": 0.0, "max": 1.0, "step": 0.01, "display": "slider"}),
                "iterations": ("INT", {"default": 1, "min": 1, "max": 5, "step": 1, "display": "slider"}),
                "preserve_edges": ("BOOLEAN", {"default": True}),
                "channel_mode": (["RGB", "Luminance Only"], {"default": "RGB"}),
                "optimization_mode": (["Quality", "Balanced", "Speed"], {"default": "Balanced"}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "apply_surface_blur"
    CATEGORY = "ShinyTools"

    def apply_surface_blur(self, image, radius, threshold, softness, iterations, preserve_edges, 
                          channel_mode, optimization_mode):
        # Start timing for performance metrics
        start_time = time.time()
        
        # Convert from torch tensor to numpy array
        img = 255. * image.cpu().numpy()
        
        batch_size, height, width, channels = img.shape
        result = []
        
        for b in range(batch_size):
            # Process each image in the batch
            img_processed = img[b].astype(np.uint8).copy()
            
            # Apply surface blur
            for i in range(iterations):
                if channel_mode == "RGB":
                    # Choose processing method based on optimization mode
                    if optimization_mode == "Speed":
                        # Fast path: Use joint bilateral filter on all channels at once
                        img_processed = self.fast_surface_blur_rgb(img_processed, radius, threshold, softness, preserve_edges)
                    elif optimization_mode == "Balanced":
                        # Balanced path: Process channels in parallel
                        img_processed = self.balanced_surface_blur_rgb(img_processed, radius, threshold, softness, preserve_edges)
                    else:  # Quality
                        # Original path: Process each channel with full algorithm
                        for c in range(3):
                            img_processed[..., c] = self.surface_blur_channel(
                                img_processed[..., c], radius, threshold, softness, preserve_edges, optimization_mode)
                else:
                    # Process only luminance channel in LAB color space
                    lab = cv2.cvtColor(img_processed, cv2.COLOR_RGB2LAB)
                    l, a, b_ch = cv2.split(lab)
                    
                    # Apply surface blur to L channel only
                    l = self.surface_blur_channel(l, radius, threshold, softness, preserve_edges, optimization_mode)
                    
                    # Merge channels and convert back to RGB
                    lab = cv2.merge([l, a, b_ch])
                    img_processed = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
            
            result.append(img_processed)
        
        # Print timing information for debugging/feedback
        elapsed = time.time() - start_time
        print(f"Surface Blur completed in {elapsed:.2f}s (Mode: {optimization_mode}, Radius: {radius})")
        
        # Convert back to torch tensor
        result_tensor = torch.from_numpy(np.array(result).astype(np.float32) / 255.0)
        return (result_tensor,)
    
    def fast_surface_blur_rgb(self, image, radius, threshold, softness, preserve_edges):
        """
        Fast RGB surface blur using OpenCV's built-in filters
        
        Args:
            image: RGB image as numpy array
            radius: Filter radius
            threshold: Intensity threshold
            softness: Transition softness (0-1)
            preserve_edges: Whether to preserve edges
            
        Returns:
            Filtered RGB image
        """
        if not preserve_edges:
            # Simple Gaussian blur if edge preservation is not needed
            return cv2.GaussianBlur(image, (2*radius+1, 2*radius+1), 0)
        
        # For edge preservation, use bilateral filter with parameters 
        # adapted from the threshold and radius
        d = -1  # Compute from sigma_space
        sigma_color = threshold * (1 + softness)
        sigma_space = radius / 2.5
        
        # Bilateral filter preserves edges while smoothing
        result = cv2.bilateralFilter(image, d, sigma_color, sigma_space)
        
        return result
    
    def balanced_surface_blur_rgb(self, image, radius, threshold, softness, preserve_edges):
        """
        Balanced RGB surface blur using parallel processing
        
        Args:
            image: RGB image as numpy array
            radius: Filter radius
            threshold: Intensity threshold
            softness: Transition softness (0-1)
            preserve_edges: Whether to preserve edges
            
        Returns:
            Filtered RGB image
        """
        # Split into channels
        channels = cv2.split(image)
        result_channels = [None, None, None]
        
        # Process channels in parallel
        with ThreadPoolExecutor(max_workers=3) as executor:
            # Submit each channel for processing
            futures = [
                executor.submit(
                    self.surface_blur_channel, 
                    channels[i], 
                    radius, 
                    threshold, 
                    softness, 
                    preserve_edges,
                    "Balanced"
                ) for i in range(3)
            ]
            
            # Collect results
            for i, future in enumerate(futures):
                result_channels[i] = future.result()
        
        # Merge channels
        return cv2.merge(result_channels)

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
        # Direct implementation of guided filter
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

    def surface_blur_channel(self, channel, radius, threshold, softness, preserve_edges, optimization_mode="Quality"):
        """
        Apply surface blur to a single channel
        
        Args:
            channel: Single channel image (H, W) as uint8 numpy array
            radius: Filter radius
            threshold: Intensity threshold
            softness: Transition softness (0-1)
            preserve_edges: Whether to preserve edges
            optimization_mode: Performance optimization level
            
        Returns:
            Filtered channel
        """
        # Ensure radius is valid
        radius = max(1, int(radius))
        
        # If not preserving edges or in fast mode, use simpler algorithms
        if not preserve_edges:
            # Simple Gaussian blur as fallback
            kernel_size = 2 * radius + 1
            return cv2.GaussianBlur(channel, (kernel_size, kernel_size), 0)
        
        # Fast path for speed-optimized mode
        if optimization_mode == "Speed":
            # Use bilateral filter as a fast approximation of surface blur
            d = -1  # Compute from sigma_space
            sigma_color = threshold * (1.0 + softness)
            sigma_space = radius / 2.5
            return cv2.bilateralFilter(channel, d, sigma_color, sigma_space)
        
        # Balanced mode: use domain transform filter (faster than full algorithm, good quality)
        if optimization_mode == "Balanced":
            # Domain transform filter is a good approximation of surface blur
            # but much faster than the pixel-by-pixel implementation
            sigma_s = radius
            sigma_r = threshold / 255.0
            
            # OpenCV implementation if available
            if hasattr(cv2, 'dtFilter'):
                # Use OpenCV's domain transform filter
                return cv2.dtFilter(
                    channel.astype(np.float32), 
                    channel.astype(np.float32), 
                    sigma_s, 
                    sigma_r, 
                    cv2.DTF_NC
                ).astype(np.uint8)
            else:
                # Fall back to our custom guided filter implementation
                guide = channel.astype(np.float32)
                src = channel.astype(np.float32)
                r = radius
                eps = (threshold / 30.0) ** 2  # Convert threshold to epsilon
                
                # Guided filter preserves edges while being much faster
                dst = self.guided_filter(guide, src, r, eps)
                return dst.astype(np.uint8)
        
        # Quality mode: Full implementation of surface blur
        # Convert to float for processing
        channel_float = channel.astype(np.float32)
        height, width = channel.shape
        
        # Calculate softness parameters
        if softness > 0:
            lower_threshold = threshold * (1 - softness)
            upper_threshold = threshold * (1 + softness)
        else:
            lower_threshold = threshold
            upper_threshold = threshold
        
        # Create a spatial weight kernel (Gaussian)
        kernel_size = 2 * radius + 1
        spatial_kernel = cv2.getGaussianKernel(kernel_size, radius / 2)
        spatial_kernel = spatial_kernel * spatial_kernel.T
        
        # Optimization: Use integral image for local statistics
        integral = cv2.integral(channel_float)
        squared_integral = cv2.integral(channel_float * channel_float)
        
        # Initialize result array
        result = np.zeros_like(channel_float)
        
        # Optimization: Pre-compute look-up indices for neighborhoods
        # This avoids repetitive max/min calculations
        x_indices = np.clip(
            np.tile(np.arange(width), (height, 1)),
            0, width - 1
        )
        y_indices = np.clip(
            np.tile(np.arange(height).reshape(-1, 1), (1, width)),
            0, height - 1
        )
        
        # For each pixel position
        for y in range(height):
            # Define neighborhood boundaries for the entire row
            y1 = max(0, y - radius)
            y2 = min(height - 1, y + radius)
            
            for x in range(width):
                # Current pixel value
                center_val = channel_float[y, x]
                
                # Define neighborhood boundaries
                x1 = max(0, x - radius)
                x2 = min(width - 1, x + radius)
                
                # Get local region efficiently using integral image
                region_sum = integral[y2+1, x2+1] - integral[y2+1, x1] - integral[y1, x2+1] + integral[y1, x1]
                region_sqsum = squared_integral[y2+1, x2+1] - squared_integral[y2+1, x1] - squared_integral[y1, x2+1] + squared_integral[y1, x1]
                count = (x2 - x1 + 1) * (y2 - y1 + 1)
                
                # Calculate local mean and standard deviation
                local_mean = region_sum / count
                local_var = (region_sqsum / count) - (local_mean * local_mean)
                local_std = np.sqrt(max(0, local_var))
                
                # Adaptive threshold based on local standard deviation
                actual_threshold = threshold * (1 + 0.1 * local_std)
                
                # Extract neighborhood
                neighborhood = channel_float[y1:y2+1, x1:x2+1]
                
                # Calculate intensity differences
                diff = np.abs(neighborhood - center_val)
                
                # Apply threshold with softness
                if softness > 0:
                    weight = np.ones_like(diff)
                    mask_transition = (diff >= lower_threshold) & (diff <= upper_threshold)
                    weight[mask_transition] = (upper_threshold - diff[mask_transition]) / (softness * threshold * 2)
                    weight[diff > upper_threshold] = 0
                else:
                    weight = (diff <= threshold).astype(np.float32)
                
                # Apply spatial weighting
                k_y1, k_y2 = radius - (y - y1), radius + (y2 - y)
                k_x1, k_x2 = radius - (x - x1), radius + (x2 - x)
                spatial_weight = spatial_kernel[k_y1:k_y2+1, k_x1:k_x2+1]
                
                # Combined weighting
                combined_weight = weight * spatial_weight
                weight_sum = np.sum(combined_weight)
                
                if weight_sum > 0:
                    # Weighted average
                    result[y, x] = np.sum(neighborhood * combined_weight) / weight_sum
                else:
                    # Fallback to original pixel value
                    result[y, x] = center_val
        
        # Ensure output is in valid range and convert back to uint8
        return np.clip(result, 0, 255).astype(np.uint8) 