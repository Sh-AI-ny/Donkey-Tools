# ──  custom_nodes/shiny_smart_imageloader.py  ───────────────────────────
from __future__ import annotations
import os, hashlib, json
from pathlib import Path
from typing import List, Tuple

import numpy as np, torch
from PIL import Image, ImageOps, ImageSequence

import folder_paths, node_helpers
from server import PromptServer, web                 # ← REST helper
# -----------------------------------------------------------------------
# tiny REST endpoint that lists *only* files inside the requested folder
# -----------------------------------------------------------------------
@PromptServer.instance.routes.get("/shiny_smart_imageloader/list_files")
async def list_files(request):
    folder = Path(request.query.get("folder", "")).expanduser()
    if not folder.is_dir():
        return web.json_response({"files": []})
    files = [p.name for p in folder.iterdir() if p.is_file()]
    files.sort()
    return web.json_response({"files": files[:5000]})      # safety-cap
# -----------------------------------------------------------------------


class ShinySmartImageLoader:
    CATEGORY      = "ShinyTools"
    FUNCTION      = "load"
    RETURN_TYPES  = ("IMAGE", "MASK", "STRING")
    RETURN_NAMES  = ("IMAGE", "MASK", "image_path")

    # ────────────────────────────────────────────────────────────
    @classmethod
    def INPUT_TYPES(cls):
        # default folder = Comfy's input directory
        default_dir   = Path(folder_paths.get_input_directory()).expanduser()
        default_files = sorted(
            f for f in os.listdir(default_dir)
            if (default_dir/f).is_file()
        )
        # widgets ------------------------------------------------
        return {
            "required": {
                # -- folder picker -------------------------------------------------
                "folder": (
                    "STRING",
                    {
                        "default"   : str(default_dir),
                        "file_upload": True,       # opens the file browser
                        # when the user changes the folder → fetch file list
                        "pysssss.binding": [{
                            "source" : "folder",
                            "callback": [
                                # clear combo while loading
                                {"type": "set",
                                 "target": "$inputs.image.options.values",
                                 "value": []},
                                # fetch the file list
                                {"type": "fetch",
                                 "url": ("/shiny_smart_imageloader/"
                                         "list_files?folder={$source.value}"),
                                 "then": [
                                   {"type":"set",
                                    "target":"$inputs.image.options.values",
                                    "value":"$result.files"},
                                   {"type":"validate-combo"}
                                 ]}
                            ]
                        }]
                    }
                ),
                # -- image combo ---------------------------------------------------
                "image": (
                    default_files,
                    {"image_upload": True}
                ),
            }
        }

    # ────────────────────────────────────────────────────────────
    def load(self, folder: str, image: str):
        # if the user picked a *file* in the folder widget → use its parent dir
        folder_path = Path(folder).expanduser()
        if folder_path.is_file():
            folder_path = folder_path.parent

        image_path = folder_path / image
        image_path = folder_paths.get_annotated_filepath(str(image_path))

        # --- normal Comfy image-loader boilerplate --------------------------
        pil = node_helpers.pillow(Image.open, image_path)
        imgs, masks = [], []
        w = h = None
        for frame in ImageSequence.Iterator(pil):
            frame = node_helpers.pillow(ImageOps.exif_transpose, frame)
            if frame.mode == "I":
                frame = frame.point(lambda i: i * (1 / 255))
            rgb = frame.convert("RGB")

            if not imgs:
                w, h = rgb.size
            if rgb.size != (w, h):          # skip frames w/ wrong size
                continue

            arr  = np.asarray(rgb, np.float32) / 255.0
            imgs.append(torch.from_numpy(arr)[None])

            if 'A' in frame.getbands():
                alpha = np.asarray(frame.getchannel('A'), np.float32) / 255.0
                mask  = 1. - torch.from_numpy(alpha)
            elif frame.mode == 'P' and 'transparency' in frame.info:
                alpha = np.asarray(frame.convert('RGBA')
                                   .getchannel('A'), np.float32) / 255.0
                mask  = 1. - torch.from_numpy(alpha)
            else:
                mask  = torch.zeros((64, 64), dtype=torch.float32)
            masks.append(mask.unsqueeze(0))

        if len(imgs) > 1 and pil.format != "MPO":
            img_t = torch.cat(imgs, 0)
            msk_t = torch.cat(masks, 0)
        else:
            img_t, msk_t = imgs[0], masks[0]

        return img_t, msk_t, str(image_path)

    # ────────────────────────────────────────────────────────────
    @classmethod
    def IS_CHANGED(cls, folder, image):
        image_path = Path(folder).expanduser()
        if image_path.is_dir():
            image_path = image_path / image
        image_path = folder_paths.get_annotated_filepath(str(image_path))
        m = hashlib.sha256()
        with open(image_path, "rb") as f:
            m.update(f.read())
        return m.hexdigest()

    @classmethod
    def VALIDATE_INPUTS(cls, folder, image):
        p = Path(folder).expanduser()
        if p.is_dir():
            p = p / image
        if not folder_paths.exists_annotated_filepath(str(p)):
            return f"Invalid image file: {p}"
        return True


NODE_CLASS_MAPPINGS        = {"ShinySmartImageLoader": ShinySmartImageLoader}
NODE_DISPLAY_NAME_MAPPINGS = {"ShinySmartImageLoader": "Shiny Smart Image Loader"}
