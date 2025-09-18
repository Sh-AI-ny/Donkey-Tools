import os
from typing import List

import numpy as np
from PIL import Image

import folder_paths
from nodes import MAX_RESOLUTION

# -----------------------------------------------------------------------------
# Shiny Simple Saver                                               
# -----------------------------------------------------------------------------
# A ComfyUI *output‑node* that stores images to disk with no metadata or 
# optimization. Allows saving to any path, including outside the default 
# ComfyUI output directory.
# -----------------------------------------------------------------------------


class ShinySimpleSaver:
    """
    ShinySimpleSaver - Simple and fast image saver (ShinyTools pack).
    Stores each image in a batch to disk with no metadata or optimization.
    Can save to any path, including outside the default ComfyUI output directory.
    """
    CATEGORY = "ShinyTools"
    FUNCTION = "save_files"
    OUTPUT_NODE = True
    RETURN_TYPES = ()
    RETURN_NAMES = ()

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),
                "filename": ("STRING", {"default": "image", "multiline": False}),
                "path": ("STRING", {"default": "", "multiline": False}),
                "extension": (["png", "jpeg", "webp"],),
            },
            "optional": {
                "counter": ("INT", {"default": 0, "min": 0, "max": 0xFFFFFFFFFFFFFFFF}),
                "quality_jpeg_or_webp": ("INT", {"default": 95, "min": 1, "max": 100}),
                "lossless_webp": ("BOOLEAN", {"default": False}),
            }
        }

    def save_files(
        self,
        images,
        filename,
        path,
        extension,
        counter=0,
        quality_jpeg_or_webp=95,
        lossless_webp=False,
    ):
        try:
            # Handle both list and tensor batch input
            if hasattr(images, 'size') and callable(images.size):
                # torch tensor batch (B, C, H, W)
                image_list = list(images)
            elif isinstance(images, list):
                image_list = images
            else:
                image_list = [images]

            # Handle paths - try to use the provided path directly
            if path:
                # First, handle relative paths that might be under the output directory
                if not os.path.isabs(path):
                    output_path = os.path.join(folder_paths.output_directory, path)
                else:
                    # Use the absolute path directly
                    output_path = path
            else:
                # Default to output directory if no path specified
                output_path = folder_paths.output_directory
                
            # Create directory if it doesn't exist
            os.makedirs(output_path, exist_ok=True)

            filenames = self._save_images(
                image_list,
                output_path,
                filename,
                extension,
                counter,
                quality_jpeg_or_webp,
                lossless_webp,
            )

            # Determine if we're using a subfolder under the standard output directory
            output_dir = folder_paths.output_directory
            if output_path.startswith(output_dir):
                # Get the relative path for UI display
                subfolder = os.path.relpath(output_path, output_dir)
                subfolder = "" if subfolder == "." else subfolder
            else:
                # If it's outside the output directory, just return the full path
                subfolder = output_path

            ui = {
                "images": [
                    {
                        "filename": fn,
                        "subfolder": subfolder,
                        "type": "output" if output_path.startswith(output_dir) else "nonoutput",
                    }
                    for fn in filenames
                ]
            }
            return (), {"ui": ui}
        except Exception as e:
            import traceback
            print(f"[ShinySimpleSaver] Error: {e}\n{traceback.format_exc()}")
            return (), {"ui": {"error": str(e)}}

    def _save_images(
        self,
        images,
        output_path: str,
        filename_prefix: str,
        extension: str,
        counter: int,
        quality_jpeg_or_webp: int,
        lossless_webp: bool,
    ) -> List[str]:
        """Save a batch of images without metadata or optimization."""
        paths: List[str] = []
        
        # Validate inputs before processing
        if not images or len(images) == 0:
            print("[ShinySimpleSaver] Warning: No images to save")
            return paths
        
        try:
            # Get batch size for naming multiple images
            batch_size = len(images) if isinstance(images, list) else 1
            
            for idx, tensor in enumerate(images):
                try:
                    # Safely convert tensor to numpy array for PIL
                    if hasattr(tensor, 'cpu') and callable(getattr(tensor, 'cpu')):
                        # Handle PyTorch tensor
                        tensor = tensor.cpu()
                        
                    if hasattr(tensor, 'numpy') and callable(getattr(tensor, 'numpy')):
                        # Convert to numpy array
                        arr = tensor.numpy()
                        
                        # Check tensor shape and transpose if needed
                        if arr.ndim == 3 and arr.shape[0] in [1, 3, 4]:  # CHW format
                            arr = arr.transpose(1, 2, 0)
                        
                        # Scale to 0-255 range if needed
                        if arr.max() <= 1.0:
                            arr = (arr * 255).clip(0, 255).astype(np.uint8)
                        else:
                            arr = arr.clip(0, 255).astype(np.uint8)
                    else:
                        # Direct numpy array
                        arr = tensor
                        
                    # Create PIL image
                    img = Image.fromarray(arr)
                    
                    # Generate filename with counter
                    idx_counter = counter + idx
                    fname = f"{filename_prefix}_{idx_counter:05d}" if batch_size > 1 or counter > 0 else filename_prefix
                    
                    # Save the file based on extension type - no optimization
                    if extension == "png":
                        filename = f"{fname}.png"
                        file_path = os.path.join(output_path, filename)
                        img.save(file_path)
                    else:
                        filename = f"{fname}.{extension}"
                        file_path = os.path.join(output_path, filename)
                        img.save(file_path, quality=quality_jpeg_or_webp, lossless=lossless_webp)
                    
                    paths.append(filename)
                    print(f"[ShinySimpleSaver] Saved image to: {file_path}")
                    
                except Exception as e:
                    import traceback
                    print(f"[ShinySimpleSaver] Error saving image {idx}: {e}\n{traceback.format_exc()}")
                    # Continue with next image instead of failing entirely
                    
            return paths
        except Exception as e:
            import traceback
            print(f"[ShinySimpleSaver] Error in _save_images: {e}\n{traceback.format_exc()}")
            return paths


# -----------------------------------------------------------------------------
# Local test (optional)                                                         
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    import torch

    saver = ShinySimpleSaver()
    dummy = torch.zeros(1, 3, 32, 32)
    saver.save_files(
        images=dummy,
        filename="test_image",
        path="test_output",
        extension="png",
        counter=1,
    )
    print("Test complete") 