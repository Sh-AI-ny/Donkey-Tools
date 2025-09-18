import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import torch

class ShinyBorder:
    """
    Add customizable borders to images with adjustable thickness, color, and feathering effects.
    Supports solid colors, gradients, and various border styles for professional artwork.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "border_thickness": ("INT", {"default": 20, "min": 0, "max": 200, "step": 1}),
                "border_color": ("STRING", {"default": "#000000", "multiline": False}),
                "border_style": (["solid", "gradient_inward", "gradient_outward", "double"], {"default": "solid"}),
            },
            "optional": {
                "feather_amount": ("INT", {"default": 0, "min": 0, "max": 50, "step": 1}),
                "opacity": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 1.0, "step": 0.01}),
                "gradient_color": ("STRING", {"default": "#FFFFFF", "multiline": False}),
                "preserve_aspect": ("BOOLEAN", {"default": True}),
            }
        }
    
    RETURN_TYPES = ("IMAGE",)
    FUNCTION = "add_border"
    CATEGORY = "shinytools/image"
    
    @staticmethod
    def tensor_to_hwc_uint8(t):
        """Convert torch tensor to H×W×C uint8 numpy array."""
        if hasattr(t, "detach"):
            t = t.detach().cpu().numpy()
        
        t = np.asarray(t)
        
        if t.ndim == 4:
            t = t[0]  # Take first item from batch
        
        if t.ndim == 2:
            t = t[:, :, None]
        
        if t.dtype != np.uint8:
            if t.max() <= 1.0:
                t = (t * 255.0).clip(0, 255)
            t = t.astype(np.uint8)
        
        return t
    
    @staticmethod
    def pil_to_tensor(pil):
        """Convert PIL Image to torch tensor in ComfyUI format (1×H×W×C)."""
        arr = np.asarray(pil).astype(np.float32) / 255.0
        if arr.ndim == 2:
            arr = arr[:, :, None]
        return torch.from_numpy(arr).unsqueeze(0)
    
    def hex_to_rgb(self, hex_color):
        """Convert hex color to RGB tuple."""
        hex_color = hex_color.lstrip('#')
        if len(hex_color) == 3:
            hex_color = ''.join([c*2 for c in hex_color])
        try:
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        except ValueError:
            return (0, 0, 0)  # Default to black on error
    
    def create_gradient_border(self, width, height, thickness, color1, color2, direction="inward"):
        """Create a gradient border mask."""
        border = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(border)
        
        # Create the border rectangle
        draw.rectangle([0, 0, width-1, height-1], outline=color1, width=thickness)
        
        if direction == "inward":
            # Create inner gradient
            for i in range(thickness):
                alpha = int(255 * (1 - i / thickness))
                color = (*color1[:3], alpha) if len(color1) == 3 else (*color1[:3], min(255, color1[3] * alpha // 255))
                draw.rectangle([i, i, width-1-i, height-1-i], outline=color, width=1)
        else:  # outward
            # Create outer gradient effect
            temp_img = Image.new('RGBA', (width + thickness*2, height + thickness*2), (0, 0, 0, 0))
            temp_draw = ImageDraw.Draw(temp_img)
            
            for i in range(thickness):
                alpha = int(255 * (i / thickness))
                color = (*color1[:3], alpha) if len(color1) == 3 else (*color1[:3], min(255, color1[3] * alpha // 255))
                temp_draw.rectangle([thickness-i, thickness-i, width+thickness+i-1, height+thickness+i-1], 
                                  outline=color, width=1)
            
            # Crop back to original size
            border = temp_img.crop((thickness, thickness, width + thickness, height + thickness))
        
        return border
    
    def add_border(self, image, border_thickness, border_color, border_style, 
                   feather_amount=0, opacity=1.0, gradient_color="#FFFFFF", preserve_aspect=True):
        
        if border_thickness == 0:
            return (image,)
        
        img_np = self.tensor_to_hwc_uint8(image)
        h, w, c = img_np.shape
        
        # Convert to PIL
        if c == 1:
            pil_img = Image.fromarray(img_np.squeeze(), mode='L').convert('RGBA')
        elif c == 3:
            pil_img = Image.fromarray(img_np, mode='RGB').convert('RGBA')
        else:
            pil_img = Image.fromarray(img_np, mode='RGBA')
        
        # Parse colors
        border_rgb = self.hex_to_rgb(border_color)
        gradient_rgb = self.hex_to_rgb(gradient_color)
        
        # Apply opacity to border color
        border_rgba = (*border_rgb, int(255 * opacity))
        
        # Calculate new dimensions
        new_w = w + 2 * border_thickness
        new_h = h + 2 * border_thickness
        
        # Create bordered image
        if border_style == "solid":
            # Simple solid border
            bordered = Image.new('RGBA', (new_w, new_h), border_rgba)
            bordered.paste(pil_img, (border_thickness, border_thickness))
            
        elif border_style == "gradient_inward":
            # Gradient from border color to transparent inward
            bordered = Image.new('RGBA', (new_w, new_h), (0, 0, 0, 0))
            bordered.paste(pil_img, (border_thickness, border_thickness))
            
            # Create gradient border
            gradient_border = self.create_gradient_border(new_w, new_h, border_thickness, 
                                                        border_rgba, (0, 0, 0, 0), "inward")
            bordered = Image.alpha_composite(bordered, gradient_border)
            
        elif border_style == "gradient_outward":
            # Gradient from solid to gradient color outward
            bordered = Image.new('RGBA', (new_w, new_h), gradient_rgb + (int(255 * opacity),))
            bordered.paste(pil_img, (border_thickness, border_thickness))
            
            gradient_border = self.create_gradient_border(new_w, new_h, border_thickness, 
                                                        border_rgba, gradient_rgb + (int(255 * opacity),), "outward")
            bordered = Image.alpha_composite(bordered, gradient_border)
            
        elif border_style == "double":
            # Double border: outer and inner
            bordered = Image.new('RGBA', (new_w, new_h), border_rgba)
            bordered.paste(pil_img, (border_thickness, border_thickness))
            
            # Add inner border with gradient color
            inner_thickness = max(1, border_thickness // 3)
            draw = ImageDraw.Draw(bordered)
            inner_color = gradient_rgb + (int(255 * opacity),)
            
            # Draw inner border
            for i in range(inner_thickness):
                draw.rectangle([border_thickness - i - 1, border_thickness - i - 1, 
                              new_w - border_thickness + i, new_h - border_thickness + i], 
                             outline=inner_color, width=1)
        
        else:
            # Fallback to solid
            bordered = Image.new('RGBA', (new_w, new_h), border_rgba)
            bordered.paste(pil_img, (border_thickness, border_thickness))
        
        # Apply feathering if requested
        if feather_amount > 0:
            # Create a mask for feathering the border edges
            mask = Image.new('L', (new_w, new_h), 255)
            mask_draw = ImageDraw.Draw(mask)
            
            # Draw feather gradient on edges
            for i in range(feather_amount):
                alpha = int(255 * (i / feather_amount))
                mask_draw.rectangle([i, i, new_w-1-i, new_h-1-i], outline=alpha, width=1)
            
            # Apply gaussian blur to smooth the feathering
            mask = mask.filter(ImageFilter.GaussianBlur(radius=feather_amount/3))
            
            # Apply the feathering mask
            feathered = Image.new('RGBA', (new_w, new_h), (0, 0, 0, 0))
            feathered.paste(bordered, mask=mask)
            bordered = feathered
        
        # Convert back to RGB if original was RGB
        if c == 3:
            # Create a white background and composite
            final_img = Image.new('RGB', (new_w, new_h), 'white')
            final_img.paste(bordered, mask=bordered if bordered.mode == 'RGBA' else None)
            bordered = final_img
        
        return (self.pil_to_tensor(bordered),)