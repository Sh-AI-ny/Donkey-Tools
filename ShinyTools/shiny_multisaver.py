import os
import json
import hashlib
from datetime import datetime
from typing import List

import numpy as np
from PIL import Image, PngImagePlugin

# Safely import piexif - it might not be available in all ComfyUI installations
try:
    import piexif
    import piexif.helper
    PIEXIF_AVAILABLE = True
except ImportError:
    print("[ShinyMultiSaver] Warning: piexif library not found. JPEG/WEBP metadata will be disabled.")
    PIEXIF_AVAILABLE = False

import folder_paths
import comfy.samplers
from nodes import MAX_RESOLUTION

# -----------------------------------------------------------------------------
# Shiny Image Saver with Metadata                                               
# -----------------------------------------------------------------------------
# A ComfyUI *output‑node* that stores each image in a batch to disk and embeds
# richly‑formatted generation metadata (prompt, sampler, model hash, etc.) in
# PNG text chunks **or** JPEG/WEBP EXIF.
# -----------------------------------------------------------------------------
# Compared to the reference *ImageSaveWithMetadata* node this variant:
#   • Lives under the **ShinyTools** menu category.
#   • Uses helper functions bundled below so it remains self‑contained (no
#     external util imports required).
# -----------------------------------------------------------------------------


# ------------------------------------------------------------------
# Small helper utilities (self‑contained)                            
# ------------------------------------------------------------------

def _safe_ts(fmt: str) -> str:
    """Safe strftime that falls back to ISO stamp if *fmt* is invalid."""
    try:
        return datetime.now().strftime(fmt)
    except Exception:
        return datetime.now().strftime("%Y‑%m‑%d‑%H%M%S")


def make_filename(template: str, seed: int, modelname: str, counter: int, time_fmt: str) -> str:
    return (
        template
        .replace("%seed", str(seed))
        .replace("%model", parse_name(modelname))
        .replace("%counter", str(counter))
        .replace("%time", _safe_ts(time_fmt))
    )


def make_pathname(template: str, seed: int, modelname: str, counter: int, time_fmt: str) -> str:
    out = make_filename(template, seed, modelname, counter, time_fmt)
    return out if out else "."  # avoid empty path → current dir


def parse_name(path: str) -> str:
    return os.path.splitext(os.path.basename(path))[0]


def calculate_sha256(file_path: str, chunk_size: int = 1 << 20) -> str:
    """Calculate SHA256 hash of a file, with safe error handling."""
    if not file_path or not os.path.isfile(file_path):
        return "unknown"  # Safe fallback if file doesn't exist
        
    try:
        sha = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(chunk_size), b""):
                sha.update(chunk)
        return sha.hexdigest()
    except Exception as e:
        print(f"[ShinyMultiSaver] Error calculating SHA256: {e}")
        return "unknown"


def handle_whitespace(text: str) -> str:
    """Collapse consecutive whitespace (incl. newlines) to single spaces."""
    return " ".join(text.split())


class ShinyMultiSaver:
    """
    ShinyMultiSaver - Save images to disk with embedded metadata (ShinyTools pack).
    Stores each image in a batch to disk and embeds generation metadata in PNG text chunks or JPEG/WEBP EXIF.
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
                "filename": ("STRING", {"default": "%time_%seed", "multiline": False}),
                "path": ("STRING", {"default": "", "multiline": False}),
                "extension": (["png", "jpeg", "webp"],),
                "steps": ("INT", {"default": 20, "min": 1, "max": 10000}),
                "cfg": ("FLOAT", {"default": 8.0, "min": 0.0, "max": 100.0}),
                "modelname": (folder_paths.get_filename_list("checkpoints"),),
                "sampler_name": (comfy.samplers.KSampler.SAMPLERS,),
                "scheduler": (comfy.samplers.KSampler.SCHEDULERS,),
            },
            "optional": {
                "positive": ("STRING", {"default": "unknown", "multiline": True}),
                "negative": ("STRING", {"default": "unknown", "multiline": True}),
                "seed_value": ("INT", {"default": 0, "min": 0, "max": 0xFFFFFFFFFFFFFFFF}),
                "width": ("INT", {"default": 512, "min": 1, "max": MAX_RESOLUTION, "step": 8}),
                "height": ("INT", {"default": 512, "min": 1, "max": MAX_RESOLUTION, "step": 8}),
                "lossless_webp": ("BOOLEAN", {"default": True}),
                "quality_jpeg_or_webp": ("INT", {"default": 100, "min": 1, "max": 100}),
                "counter": ("INT", {"default": 0, "min": 0, "max": 0xFFFFFFFFFFFFFFFF}),
                "time_format": ("STRING", {"default": "%Y-%m-%d-%H%M%S", "multiline": False}),
            },
            "hidden": {
                "prompt": "PROMPT",
                "extra_pnginfo": "EXTRA_PNGINFO",
            },
        }

    def save_files(
        self,
        images,
        seed_value,
        steps,
        cfg,
        sampler_name,
        scheduler,
        positive,
        negative,
        modelname,
        quality_jpeg_or_webp,
        lossless_webp,
        width,
        height,
        counter,
        filename,
        path,
        extension,
        time_format,
        prompt=None,
        extra_pnginfo=None,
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

            filename = make_filename(filename, seed_value, modelname, counter, time_format)
            path = make_pathname(path, seed_value, modelname, counter, time_format)
            output_dir = folder_paths.output_directory
            output_path = os.path.join(output_dir, path)
            os.makedirs(output_path, exist_ok=True)

            ckpt_path = folder_paths.get_full_path("checkpoints", modelname)
            basemodelname = parse_name(modelname)
            modelhash = calculate_sha256(ckpt_path)[:10] if ckpt_path else "unknown"
            comment = (
                f"{handle_whitespace(positive)}\n"
                f"Negative prompt: {handle_whitespace(negative)}\n"
                f"Steps: {steps}, Sampler: {sampler_name}{f'_{scheduler}' if scheduler != 'normal' else ''}, "
                f"CFG Scale: {cfg}, Seed: {seed_value}, Size: {width}x{height}, "
                f"Model hash: {modelhash}, Model: {basemodelname}, Version: ComfyUI"
            )

            filenames = self._save_images(
                image_list,
                output_path,
                filename,
                comment,
                extension,
                quality_jpeg_or_webp,
                lossless_webp,
                prompt,
                extra_pnginfo,
            )

            subfolder = os.path.normpath(path)
            ui = {
                "images": [
                    {
                        "filename": fn,
                        "subfolder": "" if subfolder == "." else subfolder,
                        "type": "output",
                    }
                    for fn in filenames
                ]
            }
            return (), {"ui": ui}
        except Exception as e:
            import traceback
            print(f"[ShinyMultiSaver] Error: {e}\n{traceback.format_exc()}")
            return (), {"ui": {"error": str(e)}}

    def _save_images(
        self,
        images,
        output_path: str,
        filename_prefix: str,
        comment: str,
        extension: str,
        quality_jpeg_or_webp: int,
        lossless_webp: bool,
        prompt=None,
        extra_pnginfo=None,
    ) -> List[str]:
        """Save a batch of images with metadata."""
        paths: List[str] = []
        
        # Validate inputs before processing
        if not images or len(images) == 0:
            print("[ShinyMultiSaver] Warning: No images to save")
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
                    
                    # Add index suffix for batch output
                    fname = filename_prefix + (f"_{idx+1:02d}" if batch_size > 1 else "")
                    
                    if extension == "png":
                        meta = PngImagePlugin.PngInfo()
                        meta.add_text("parameters", comment)
                        if prompt is not None:
                            meta.add_text("prompt", json.dumps(prompt))
                        if extra_pnginfo is not None:
                            for k in extra_pnginfo:
                                meta.add_text(k, json.dumps(extra_pnginfo[k]))
                        filename = f"{fname}.png"
                        img.save(os.path.join(output_path, filename), pnginfo=meta, optimize=True)
                    else:
                        filename = f"{fname}.{extension}"
                        file_path = os.path.join(output_path, filename)
                        img.save(file_path, optimize=True, quality=quality_jpeg_or_webp, lossless=lossless_webp)
                        
                        # Add EXIF metadata if piexif is available
                        if PIEXIF_AVAILABLE:
                            try:
                                exif_bytes = piexif.dump({
                                    "Exif": {
                                        piexif.ExifIFD.UserComment: piexif.helper.UserComment.dump(comment, encoding="unicode")
                                    }
                                })
                                piexif.insert(exif_bytes, file_path)
                            except Exception as e:
                                print(f"[ShinyMultiSaver] Warning: Could not add EXIF metadata: {e}")
                    paths.append(filename)
                    
                except Exception as e:
                    import traceback
                    print(f"[ShinyMultiSaver] Error saving image {idx}: {e}\n{traceback.format_exc()}")
                    # Continue with next image instead of failing entirely
                    
            return paths
        except Exception as e:
            import traceback
            print(f"[ShinyMultiSaver] Error in _save_images: {e}\n{traceback.format_exc()}")
            return paths


# -----------------------------------------------------------------------------
# Local test (optional)                                                         
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    import torch

    saver = ShinyMultiSaver()
    dummy = torch.zeros(1, 3, 32, 32)
    saver.save_files(
        images=dummy,
        seed_value=12345,
        steps=20,
        cfg=7.5,
        sampler_name="euler",
        scheduler="normal",
        positive="a cat sitting on a chair",
        negative="",
        modelname=folder_paths.get_filename_list("checkpoints")[0] if folder_paths.get_filename_list("checkpoints") else "model.safetensors",
        quality_jpeg_or_webp=100,
        lossless_webp=True,
        width=512,
        height=512,
        counter=0,
        filename="%time_%seed",
        path="unit_test",
        extension="png",
        time_format="%Y%m%d-%H%M%S",
    )
    print("Saved test image(s) →", os.path.join(folder_paths.output_directory, "unit_test"))
