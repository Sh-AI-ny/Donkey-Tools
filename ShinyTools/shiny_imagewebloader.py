import os
import requests
import io
import torch
import numpy as np
from PIL import Image

import folder_paths
from nodes import PreviewImage

class ShinyImageWebLoader:
    """
    ShinyImageWebLoader - Load images from URLs or local paths (ShinyTools pack).
    Can load from HTTP/HTTPS URLs or local file paths.
    """
    CATEGORY = "ShinyTools"
    FUNCTION = "load_image"
    RETURN_TYPES = ("IMAGE", "MASK")
    RETURN_NAMES = ("IMAGE", "MASK")
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "url_or_path": ("STRING", {"default": "", "multiline": False}),
            },
            "optional": {
                "local_folder": ("STRING", {"default": "", "multiline": False}),
                "default_path": ("STRING", {"default": "", "multiline": False}),
                "fallback_url": ("STRING", {"default": "", "multiline": False}),
            }
        }
    
    def load_image(self, url_or_path, local_folder="", default_path="", fallback_url=""):
        """Load an image from a URL or path"""
        try:
            # Initialize variables
            image = None
            img_path = ""
            
            # Normalize the URL/path
            url_or_path = url_or_path.strip()
            
            # Handle when input is empty
            if not url_or_path:
                if default_path:
                    url_or_path = default_path
                elif fallback_url:
                    url_or_path = fallback_url
                else:
                    # If still empty, raise an error
                    raise ValueError("No URL or path provided and no fallback/default specified")
            
            # Check if it's a URL (starts with http:// or https://)
            if url_or_path.startswith(("http://", "https://")):
                print(f"[ShinyImageWebLoader] Loading image from URL: {url_or_path}")
                
                response = requests.get(url_or_path, stream=True, timeout=10)
                if response.status_code == 200:
                    # Load the image from the response content
                    image = Image.open(io.BytesIO(response.content))
                    img_path = url_or_path
                else:
                    # Try fallback if available
                    if fallback_url:
                        print(f"[ShinyImageWebLoader] URL failed, trying fallback URL: {fallback_url}")
                        fallback_response = requests.get(fallback_url, stream=True, timeout=10)
                        if fallback_response.status_code == 200:
                            image = Image.open(io.BytesIO(fallback_response.content))
                            img_path = fallback_url
                        else:
                            raise ValueError(f"Failed to load image from URL: {url_or_path} and fallback failed")
                    else:
                        raise ValueError(f"Failed to load image from URL: {url_or_path}, status code: {response.status_code}")
            else:
                # Handle local path
                # Check if the path is absolute or relative
                if os.path.isabs(url_or_path):
                    if os.path.isfile(url_or_path):
                        img_path = url_or_path
                    else:
                        # Try fallback
                        if fallback_url:
                            return self.load_image(fallback_url, local_folder, "", "")
                        raise ValueError(f"Local file not found: {url_or_path}")
                else:
                    # Handle relative path
                    # First try in specified local folder if provided
                    if local_folder:
                        combined_path = os.path.join(local_folder, url_or_path)
                        if os.path.isfile(combined_path):
                            img_path = combined_path
                    
                    # Next try in Comfy input directory
                    if not img_path:
                        input_dir = folder_paths.get_input_directory()
                        combined_path = os.path.join(input_dir, url_or_path)
                        if os.path.isfile(combined_path):
                            img_path = combined_path
                    
                    # Next try in workspace root
                    if not img_path:
                        root_combined = os.path.join(os.getcwd(), url_or_path)
                        if os.path.isfile(root_combined):
                            img_path = root_combined
                    
                    # Try fallback URL if all else fails
                    if not img_path and fallback_url:
                        return self.load_image(fallback_url, local_folder, "", "")
                    
                    if not img_path:
                        raise ValueError(f"Could not find local file: {url_or_path} in any of the search paths")
                
                # If we got here, we have a valid file path
                print(f"[ShinyImageWebLoader] Loading image from path: {img_path}")
                image = Image.open(img_path)
            
            # Convert to RGB if needed
            if image.mode == "RGBA":
                # Create mask from alpha channel
                mask = np.array(image.getchannel("A")).astype(np.float32) / 255.0
                mask = torch.from_numpy(mask).unsqueeze(0)
                
                # Create RGB image
                image = image.convert("RGB")
            else:
                # No mask
                image = image.convert("RGB")
                mask = torch.zeros((1, image.height, image.width), dtype=torch.float32)
            
            # Convert to tensor
            img_tensor = torch.from_numpy(np.array(image).astype(np.float32) / 255.0).permute(2, 0, 1)
            
            # Add batch dimension
            img_tensor = img_tensor.unsqueeze(0)
            mask = mask.unsqueeze(0)
            
            print(f"[ShinyImageWebLoader] Successfully loaded image with shape: {img_tensor.shape}")
            return (img_tensor, mask)
        
        except Exception as e:
            print(f"[ShinyImageWebLoader] Error: {e}")
            # Create a small red 64x64 image to indicate error
            error_image = torch.zeros((1, 3, 64, 64))
            error_image[0, 0, :, :] = 1.0  # Red channel
            error_mask = torch.zeros((1, 1, 64, 64))
            return (error_image, error_mask)

# Test function
if __name__ == "__main__":
    loader = ShinyImageWebLoader()
    # Test with a URL
    test_url = "https://example.com/image.jpg"
    img, mask = loader.load_image(test_url)
    print(f"Loaded image: {img.shape}, mask: {mask.shape}") 