import os
import random
import folder_paths
from PIL import Image
import numpy as np
import torch

class ShinyPreviewer:
    """ShinyPreviewer - A simple viewer that shows image and mask side by side"""
    
    def __init__(self):
        self.output_dir = folder_paths.get_temp_directory()
        self.type = "temp"
        self.prefix_append = "_shiny_" + ''.join(random.choice("abcdefghijklmnopqrstupvxyz") for x in range(5))
        self.compress_level = 1
        
        # Create the temporary directory if it doesn't exist
        os.makedirs(os.path.join(self.output_dir, "shiny_preview"), exist_ok=True)
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "images": ("IMAGE",),
            },
            "optional": {
                "mask": ("MASK",),
            },
            "hidden": {"prompt": "PROMPT", "extra_pnginfo": "EXTRA_PNGINFO"},
        }
    
    RETURN_TYPES = ()
    FUNCTION = "preview_images"
    CATEGORY = "ShinyTools"
    OUTPUT_NODE = True
    
    def preview_images(self, images, mask=None, prompt=None, extra_pnginfo=None):
        # Get the first image if it's a batch
        if len(images.shape) == 4:
            image = images[0]
        else:
            image = images
            
        # Convert tensor to numpy image
        i = 255. * image.cpu().numpy()
        img = Image.fromarray(np.clip(i, 0, 255).astype(np.uint8))
        
        # Combine with mask if provided
        if mask is not None:
            # Get the first mask if it's a batch
            if len(mask.shape) > 2:
                mask_tensor = mask[0] if len(mask.shape) == 4 else mask
            else:
                mask_tensor = mask
                
            # Create a red-tinted version of the mask for better visibility
            mask_array = mask_tensor.cpu().numpy()
            mask_rgb = np.zeros((mask_array.shape[0], mask_array.shape[1], 3), dtype=np.uint8)
            mask_rgb[:, :, 0] = (mask_array * 255).astype(np.uint8)  # Red channel
            mask_img = Image.fromarray(mask_rgb)
            
            # Create a new image with both side by side
            combined_width = img.width + mask_img.width
            combined_height = max(img.height, mask_img.height)
            combined = Image.new('RGB', (combined_width, combined_height))
            
            # Paste the images
            combined.paste(img, (0, 0))
            combined.paste(mask_img, (img.width, 0))
            
            # Use the combined image
            img = combined
        
        # Save the image to the temp directory
        filename = f"{self.prefix_append}_{random.randint(1, 10000000)}.png"
        filepath = os.path.join(self.output_dir, "shiny_preview", filename)
        img.save(filepath, compress_level=self.compress_level)
        
        # Return the preview info for UI
        return {"ui": {"images": [{
            "filename": filename,
            "subfolder": "shiny_preview",
            "type": self.type
        }]}}

# Register the node
NODE_CLASS_MAPPINGS = {
    "ShinyPreviewer": ShinyPreviewer
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ShinyPreviewer": "Shiny Image+Mask Previewer"
}
