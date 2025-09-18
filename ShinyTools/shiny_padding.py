import numpy as np
from PIL import Image
import torch

class ShinyPadding:
    """
    Pad an image to the requested aspect‑ratio by sampling the last 5 px
    on each side, averaging them, and filling the gap with that colour,
    then resize to the requested absolute size.
    """
    # -------- ComfyUI I/O spec -------------------------------------------
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),                                    # torch tensor B×H×W×C
                "target_size": ("INT",   {"default": 1024, "min": 1, "max": 8192}),
                "target_ratio": ("FLOAT", {"default": 1.0, "min": 0.1, "max": 10.0, "step": 0.01}),
            }
        }
    
    RETURN_TYPES = ("IMAGE",)
    FUNCTION     = "pad_image"
    CATEGORY     = "shinytools/image"
    
    # -------- helpers -----------------------------------------------------
    @staticmethod
    def tensor_to_hwc_uint8(t):
        """
        Accept torch tensor B×H×W×C, return H×W×C uint8 numpy array.
        """
        if hasattr(t, "detach"):                           # torch tensor
            t = t.detach().cpu().numpy()
        
        t = np.asarray(t)
        
        # Strip batch dimension if present
        if t.ndim == 4:
            t = t[0]  # Take first item from batch
        
        # Handle grayscale
        if t.ndim == 2:
            t = t[:, :, None]
        
        # Convert to uint8 if needed
        if t.dtype != np.uint8:
            if t.max() <= 1.0:
                t = (t * 255.0).clip(0, 255)
            t = t.astype(np.uint8)
        
        return t
    
    @staticmethod
    def pil_to_tensor(pil):
        """
        PIL Image -> torch tensor 1×H×W×C float32 [0‑1] (ComfyUI format)
        """
        arr = np.asarray(pil).astype(np.float32) / 255.0
        # Keep as H×W×C for ComfyUI
        if arr.ndim == 2:  # grayscale
            arr = arr[:, :, None]
        return torch.from_numpy(arr).unsqueeze(0)  # Add batch dimension
    
    # -------- main --------------------------------------------------------
    def pad_image(self, image, target_size, target_ratio):
        img_np = self.tensor_to_hwc_uint8(image)     # H×W×C uint8
        h, w, *_ = img_np.shape
        
        # Requested absolute output dims
        out_w = target_size
        out_h = int(round(target_size / target_ratio))
        
        # Quick path: already correct ratio
        if abs((w / h) - (out_w / out_h)) < 0.01:
            pil = Image.fromarray(img_np).resize((out_w, out_h), Image.LANCZOS)
            return (self.pil_to_tensor(pil),)
        
        # Decide which axis to pad
        if (w / h) < (out_w / out_h):                 # need wider → pad width
            desired_w = int(round(h * (out_w / out_h)))
            pad = desired_w - w
            left, right = pad // 2, pad - pad // 2
            
            # Sample and average edge pixels
            l_col = img_np[:, :min(5, w), :].mean(axis=(0, 1)).astype(np.uint8)
            r_col = img_np[:, -min(5, w):, :].mean(axis=(0, 1)).astype(np.uint8)
            
            # Create padding
            l_pad = np.tile(l_col, (h, left, 1))
            r_pad = np.tile(r_col, (h, right, 1))
            
            # Concatenate
            img_np = np.concatenate([l_pad, img_np, r_pad], axis=1)
            
        else:                                         # need taller → pad height
            desired_h = int(round(w * (out_h / out_w)))
            pad = desired_h - h
            top, bottom = pad // 2, pad - pad // 2
            
            # Sample and average edge pixels
            t_row = img_np[:min(5, h), :, :].mean(axis=(0, 1)).astype(np.uint8)
            b_row = img_np[-min(5, h):, :, :].mean(axis=(0, 1)).astype(np.uint8)
            
            # Create padding
            t_pad = np.tile(t_row, (top, w, 1))
            b_pad = np.tile(b_row, (bottom, w, 1))
            
            # Concatenate
            img_np = np.concatenate([t_pad, img_np, b_pad], axis=0)
        
        # Convert back to PIL and resize
        pil = Image.fromarray(img_np).resize((out_w, out_h), Image.LANCZOS)
        return (self.pil_to_tensor(pil),)