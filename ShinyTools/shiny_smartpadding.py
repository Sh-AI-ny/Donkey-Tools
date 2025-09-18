import numpy as np
from PIL import Image, ImageFilter
import torch
import cv2
from scipy import ndimage

class ShinySmartPadding:
    """
    Advanced padding with content-aware edge sampling and smooth feathering.
    Creates seamless padding by sampling edge pixels intelligently and blending
    with gradient-based feathering for natural transitions.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "target_size": ("INT", {"default": 1024, "min": 1, "max": 8192}),
                "target_ratio": ("FLOAT", {"default": 1.0, "min": 0.1, "max": 10.0, "step": 0.01}),
                "edge_sample_depth": ("INT", {"default": 5, "min": 1, "max": 20}),
                "feather_strength": ("FLOAT", {"default": 0.4, "min": 0.1, "max": 1.0, "step": 0.1}),
                "noise_variation": ("FLOAT", {"default": 0.03, "min": 0.0, "max": 0.2, "step": 0.01}),
            }
        }
    
    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "smart_pad_image"
    CATEGORY = "shinytools/image"
    
    @staticmethod
    def tensor_to_hwc_uint8(t):
        """Convert torch tensor to H×W×C uint8 numpy array."""
        if hasattr(t, "detach"):
            t = t.detach().cpu().numpy()
        
        t = np.asarray(t)
        if t.ndim == 4:
            t = t[0]  # Remove batch dimension
        if t.ndim == 2:
            t = t[:, :, None]  # Add channel dimension for grayscale
        
        if t.dtype != np.uint8:
            if t.max() <= 1.0:
                t = (t * 255.0).clip(0, 255)
            t = t.astype(np.uint8)
        
        return t
    
    @staticmethod
    def pil_to_tensor(pil):
        """Convert PIL Image to torch tensor in ComfyUI format."""
        arr = np.asarray(pil).astype(np.float32) / 255.0
        if arr.ndim == 2:
            arr = arr[:, :, None]
        return torch.from_numpy(arr).unsqueeze(0)
    
    def create_edge_samples(self, img_np, edge_depth, variation):
        """Create intelligent edge samples with variation."""
        h, w, c = img_np.shape
        
        # Sample from multiple depths to get color variety
        samples = {}
        
        for depth in range(1, min(edge_depth + 1, min(h, w) // 4)):
            # Top edge - average across width, keep channels
            top_sample = img_np[depth-1:depth, :, :].mean(axis=(0, 1))  # Shape: (c,)
            # Bottom edge  
            bottom_sample = img_np[h-depth:h-depth+1, :, :].mean(axis=(0, 1))  # Shape: (c,)
            # Left edge - average across height, keep channels
            left_sample = img_np[:, depth-1:depth, :].mean(axis=(0, 1))  # Shape: (c,)
            # Right edge
            right_sample = img_np[:, w-depth:w-depth+1, :].mean(axis=(0, 1))  # Shape: (c,)
            
            samples[f'top_{depth}'] = top_sample
            samples[f'bottom_{depth}'] = bottom_sample
            samples[f'left_{depth}'] = left_sample
            samples[f'right_{depth}'] = right_sample
        
        return samples
    
    def create_gradient_mask(self, shape, fade_distance):
        """Create smooth gradient mask for feathering."""
        h, w = shape
        mask = np.ones((h, w), dtype=np.float32)
        
        # Create distance transform from edges
        for i in range(min(fade_distance, h//2)):
            alpha = i / fade_distance
            mask[i, :] *= alpha
            mask[h-1-i, :] *= alpha
        
        for j in range(min(fade_distance, w//2)):
            alpha = j / fade_distance
            mask[:, j] *= alpha
            mask[:, w-1-j] *= alpha
        
        return mask
    
    def generate_smart_padding(self, samples, target_shape, side, variation):
        """Generate content-aware padding with smooth variation."""
        h, w = target_shape
        c = len(next(iter(samples.values()))) if samples else 3
        
        padding = np.zeros((h, w, c), dtype=np.float32)
        
        # Get relevant samples for this side
        side_samples = []
        for key, value in samples.items():
            if key.startswith(side):
                side_samples.append(value)
        
        if not side_samples:
            return padding.astype(np.uint8)
        
        # Use the average of all samples for this side for more stability
        avg_color = np.mean(side_samples, axis=0)
        
        # Create smooth color field
        for i in range(h):
            for j in range(w):
                base_color = avg_color.copy()
                
                # Add very subtle positional variation
                if len(side_samples) > 1:
                    if side in ['left', 'right']:
                        blend_factor = i / max(1, h-1)
                    else:
                        blend_factor = j / max(1, w-1)
                    
                    # Smoothly blend between first and last sample
                    first_sample = side_samples[0]
                    last_sample = side_samples[-1]
                    base_color = first_sample * (1 - blend_factor) + last_sample * blend_factor
                
                # Add minimal noise variation
                if variation > 0:
                    noise = np.random.normal(0, variation * 32, c)  # Much smaller noise
                    base_color = base_color + noise
                
                padding[i, j] = np.clip(base_color, 0, 255)
        
        # Apply gaussian blur for smoother result
        for c_idx in range(c):
            padding[:, :, c_idx] = ndimage.gaussian_filter(padding[:, :, c_idx], sigma=1.0)
        
        return padding.astype(np.uint8)
    
    def smart_pad_image(self, image, target_size, target_ratio, edge_sample_depth, feather_strength, noise_variation):
        img_np = self.tensor_to_hwc_uint8(image)
        h, w, *_ = img_np.shape
        
        # Calculate output dimensions
        out_w = target_size
        out_h = int(round(target_size / target_ratio))
        
        # Quick path: already correct ratio
        if abs((w / h) - (out_w / out_h)) < 0.01:
            pil = Image.fromarray(img_np).resize((out_w, out_h), Image.LANCZOS)
            return (self.pil_to_tensor(pil),)
        
        # Create intelligent edge samples
        samples = self.create_edge_samples(img_np, edge_sample_depth, noise_variation)
        
        # Determine padding direction and amount
        if (w / h) < (out_w / out_h):  # Need wider → pad width
            desired_w = int(round(h * (out_w / out_h)))
            pad = desired_w - w
            left_pad = pad // 2
            right_pad = pad - left_pad
            
            # Generate smart padding
            left_padding = self.generate_smart_padding(samples, (h, left_pad), 'left', noise_variation)
            right_padding = self.generate_smart_padding(samples, (h, right_pad), 'right', noise_variation)
            
            # Create feathering masks
            left_feather = np.linspace(0, feather_strength, min(left_pad, 30))
            right_feather = np.linspace(feather_strength, 0, min(right_pad, 30))
            
            # Apply feathering to padding
            if left_pad > 0:
                for i, alpha in enumerate(left_feather):
                    if i < left_pad:
                        left_padding[:, left_pad-1-i] = (
                            alpha * left_padding[:, left_pad-1-i] + 
                            (1-alpha) * img_np[:, 0:1, :].squeeze(1)
                        )
            
            if right_pad > 0:
                for i, alpha in enumerate(right_feather):
                    if i < right_pad:
                        right_padding[:, i] = (
                            alpha * right_padding[:, i] + 
                            (1-alpha) * img_np[:, -1:, :].squeeze(1)
                        )
            
            # Combine all parts
            img_np = np.concatenate([left_padding, img_np, right_padding], axis=1)
            
        else:  # Need taller → pad height
            desired_h = int(round(w * (out_h / out_w)))
            pad = desired_h - h
            top_pad = pad // 2
            bottom_pad = pad - top_pad
            
            # Generate smart padding
            top_padding = self.generate_smart_padding(samples, (top_pad, w), 'top', noise_variation)
            bottom_padding = self.generate_smart_padding(samples, (bottom_pad, w), 'bottom', noise_variation)
            
            # Create feathering masks
            top_feather = np.linspace(0, feather_strength, min(top_pad, 30))
            bottom_feather = np.linspace(feather_strength, 0, min(bottom_pad, 30))
            
            # Apply feathering to padding
            if top_pad > 0:
                for i, alpha in enumerate(top_feather):
                    if i < top_pad:
                        top_padding[top_pad-1-i, :] = (
                            alpha * top_padding[top_pad-1-i, :] + 
                            (1-alpha) * img_np[0:1, :, :].squeeze(0)
                        )
            
            if bottom_pad > 0:
                for i, alpha in enumerate(bottom_feather):
                    if i < bottom_pad:
                        bottom_padding[i, :] = (
                            alpha * bottom_padding[i, :] + 
                            (1-alpha) * img_np[-1:, :, :].squeeze(0)
                        )
            
            # Combine all parts
            img_np = np.concatenate([top_padding, img_np, bottom_padding], axis=0)
        
        # Final resize and return
        pil = Image.fromarray(img_np).resize((out_w, out_h), Image.LANCZOS)
        return (self.pil_to_tensor(pil),)