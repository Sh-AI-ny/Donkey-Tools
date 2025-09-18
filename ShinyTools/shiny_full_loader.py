# shiny_full_loader.py  –  ShinyTools (v 1.0)
# -------------------------------------------------------------------------
from __future__ import annotations
import asyncio, copy, glob, logging, uuid, shutil, os, time, json
from pathlib import Path
from typing import Tuple, List, Dict

import numpy as np, torch
from PIL import Image, ImageOps
import requests

import execution, server
from server import PromptServer, web
import folder_paths                              # for temp dir helper


# ───────────────────────── REST helpers ─────────────────────────
@PromptServer.instance.routes.post("/shiny_full_loader/list_files")
async def shiny_list_files(request):
    data      = await request.json()
    folder    = Path(data.get("folder_path","")).expanduser()
    patterns  = [p.strip() for p in data.get("file_pattern","*").split(",") if p.strip()]
    recursive = bool(data.get("recursive", True))

    files: List[str] = []
    if folder.exists():
        for pat in patterns:
            gpat = folder / ("**" if recursive else "") / pat
            for fp in glob.glob(str(gpat), recursive=recursive):
                p = Path(fp)
                if not p.stem.lower().endswith("_cn"):
                    files.append(p.name)
    files.sort()
    return web.json_response({"files": files[:5000]})

@PromptServer.instance.routes.get("/shiny_full_loader/api_status")
async def shiny_api_status(request):
    """Get API status and queue information"""
    try:
        # Get basic server info
        status = {
            "api_version": "1.0",
            "client_id": server.PromptServer.instance.client_id,
            "queue_size": server.PromptServer.instance.prompt_queue.qsize(),
            "server_ready": True
        }
        return web.json_response(status)
    except Exception as e:
        return web.json_response({
            "error": str(e),
            "server_ready": False
        }, status=500)


# ───────────────────────── helper functions ───────────────────────────────
def _tensor(path: Path) -> torch.Tensor:
    """Create a properly formatted tensor from an image file.
    Returns a colored placeholder on error."""
    if not path or not path.exists():
        # Return a red placeholder for missing files
        placeholder = np.zeros([64, 64, 3], dtype=np.float32)
        placeholder[:, :, 0] = 0.7  # Red tint for error indication
        return torch.from_numpy(placeholder)[None]  # Add batch dimension
        
    try:
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            
            # Debug: save a copy of the loaded image
            debug_dir = Path(folder_paths.get_temp_directory()) / "shiny_debug"
            debug_dir.mkdir(parents=True, exist_ok=True)
            im.save(debug_dir / f"debug_{path.name}")
            
            # Convert to numpy array
            arr = np.asarray(im, dtype=np.float32) / 255.0
            
            # Handle grayscale images by adding a channel dimension if needed
            if len(arr.shape) == 2:
                arr = arr[:, :, np.newaxis]
                
            # Explicitly format as [batch, height, width, channels]
            arr = arr[np.newaxis, ...]  # Add batch dimension first
            
            # Convert to tensor with correct shape
            return torch.from_numpy(arr)
    except Exception as e:
        logging.error(f"[ShinyFullLoader] Image load error: {e} for {path}")
        # Return a yellow placeholder for error
        placeholder = np.zeros([64, 64, 3], dtype=np.float32)
        placeholder[:, :, 0] = 0.7  # Red
        placeholder[:, :, 1] = 0.7  # Green (red+green=yellow)
        return torch.from_numpy(placeholder)[None]  # Add batch dimension

def _queue_next_api(prompt_dict, node_uid, next_idx, workflow_data=None, queue_front=False):
    """Queue the next image using native ComfyUI API (synchronous)"""
    try:
        # Create a copy of the prompt with the next index
        p2 = copy.deepcopy(prompt_dict)
        
        # Ensure the index is an integer - this is crucial for type compatibility
        next_idx_int = int(next_idx)
        p2[node_uid]["inputs"]["start_index"] = next_idx_int
        
        # Validate the prompt
        ok, err, outs, _ = execution.validate_prompt(p2)
        if not ok:
            logging.error(f"[ShinyFullLoader] prompt invalid: {err}")
            return None
            
        # Prepare API request body matching ComfyUI's native format
        body = {
            "client_id": server.PromptServer.instance.client_id,
            "prompt": p2,
            "extra_data": {
                "extra_pnginfo": {
                    "workflow": workflow_data or {}
                }
            }
        }
        
        # Add priority queueing support
        if queue_front:
            body["front"] = True
        
        # Get server port and host from the PromptServer instance
        host = "127.0.0.1"
        port = getattr(server.PromptServer.instance, 'port', 8188)
        
        # Make synchronous HTTP POST request to /prompt endpoint
        response = requests.post(
            f"http://{host}:{port}/prompt",
            headers={"Content-Type": "application/json"},
            json=body,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            logging.info(f"[ShinyFullLoader] Successfully queued next frame (index: {next_idx_int}), prompt_id: {result.get('prompt_id', 'unknown')}")
            return result
        else:
            try:
                error_data = response.json()
            except:
                error_data = response.text
            logging.error(f"[ShinyFullLoader] API queue failed with status {response.status_code}: {error_data}")
            return None
        
    except Exception as e:
        logging.error(f"[ShinyFullLoader] queue error: {e}")
        import traceback
        logging.error(traceback.format_exc())
        return None

def _preview_json(src: Path):
    """Create a preview JSON for the UI"""
    tmp_dir = Path(folder_paths.get_temp_directory()) / "shiny_full_preview"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    dst = tmp_dir / src.name
    shutil.copyfile(src, dst)
    return {"filename": dst.name,
            "subfolder": "shiny_full_preview",
            "type": "temp"}


# ─────────────────────────────  Node  ─────────────────────────────────────
class ShinyFullLoader:
    CATEGORY, FUNCTION = "ShinyTools", "process"

    RETURN_TYPES = ("IMAGE","IMAGE","STRING",
                    "INT","STRING","STRING","STRING")
    RETURN_NAMES = ("image","CN","text",
                    "next_index","stats","filename","path")

    # widgets ---------------------------------------------------------------
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "batch_mode" : ("BOOLEAN", {"default": True, "label_on": "Batch Mode", "label_off": "Single Mode"}),
                "folder_path": ("STRING",  {"default": "input", "file_upload": True, "tooltip": "Path to folder containing images"}),
                "file_pattern":("STRING",  {"default": "*.png,*.jpg,*.jpeg,*.gif,*.webp", "tooltip": "Comma-separated file patterns"}),
                "recursive"  : ("BOOLEAN", {"default": True, "label_on": "Recursive", "label_off": "Top Level Only"}),
                "start_index": ("INT",     {"default": 0, "min": 0, "step": 1,
                                            "control_after_generate": True, "tooltip": "Starting index for batch processing"}),
                "queue_front": ("BOOLEAN", {"default": False, "label_on": "Queue Front", "label_off": "Queue Back", "tooltip": "Add to front of queue (priority)"}),
                "debug_mode" : ("BOOLEAN", {"default": False, "label_on": "Debug On", "label_off": "Debug Off"}),
            },
            "hidden": {
                "prompt":    "PROMPT",
                "unique_id": "UNIQUE_ID",
            }
        }

    # scan folder -----------------------------------------------------------
    @staticmethod
    def _scan(folder: Path, pattern: str, rec: bool):
        """Scan for images, CN images, and text files, grouping them by base name."""
        item_map: Dict[str, Dict[str, Path]] = {}
        
        # Add .txt to patterns to ensure they are found
        pats = {p.strip() for p in pattern.split(",") if p.strip()}
        pats.add("*.txt")
        
        IMG_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}

        all_files: List[Path] = []
        try:
            for pat in pats:
                for fp in glob.glob(str(folder / ("**" if rec else "") / pat), recursive=rec):
                    all_files.append(Path(fp))

            # Sort all found files to ensure consistent overwrite logic
            all_files.sort()

            for p in all_files:
                stem = p.stem
                ext = p.suffix.lower()
                
                base_name = stem
                file_type = None

                if stem.lower().endswith("_cn"):
                    base_name = stem[:-3].rstrip('_')
                    file_type = "cn"
                elif ext in IMG_EXTS:
                    file_type = "image"
                elif ext == ".txt":
                    file_type = "text"
                    # Handle the '_ext.txt' convention from other ShinyTools nodes
                    parts = stem.rsplit('_', 1)
                    if len(parts) == 2 and parts[1].lower() in [e.strip('.') for e in IMG_EXTS]:
                        base_name = parts[0]

                if file_type:
                    item_map.setdefault(base_name, {})
                    # First file of a given type for a base_name wins due to pre-sorting
                    if file_type not in item_map[base_name]:
                        item_map[base_name][file_type] = p

            # Convert map to a list of items
            def get_mtime(paths_dict):
                # Get mtime from the primary file for sorting
                p = paths_dict.get('image') or paths_dict.get('cn') or paths_dict.get('text')
                try:
                    return p.stat().st_mtime if p else 0
                except FileNotFoundError:
                    return 0

            all_items = list(item_map.items())
            all_items.sort(key=lambda item: get_mtime(item[1]))
            
            return all_items, len(all_items)

        except Exception as e:
            logging.error(f"[ShinyFullLoader] Scan error: {e}")
            return [], 0

    # main ------------------------------------------------------------------
    def process(
    self, batch_mode: bool, folder_path: str, file_pattern: str,
    recursive: bool, start_index: int, queue_front: bool, debug_mode: bool,
    prompt, unique_id
) -> Tuple[torch.Tensor, ...]:

        # Handle potentially missing parameters (for backward compatibility)
        debug_mode = False if debug_mode is None else bool(debug_mode)
        queue_front = False if queue_front is None else bool(queue_front)
        prompt = {} if prompt is None else prompt
        unique_id = "unknown" if unique_id is None else unique_id

        folder = Path(folder_path).expanduser()
        items, total = self._scan(folder, file_pattern, recursive)

        if total == 0:
            # Return a colored placeholder for empty folder
            dummy = torch.zeros([1,64,64,3])
            dummy[0,:,:,0] = 0.5  # Add red tint
            ui = {"markdown":["<i>No files found</i>"]}
            return {"ui": ui,
                    "result": (dummy,dummy,"",start_index,"0/0","","")}

        # Ensure index is valid
        idx = max(0, min(start_index, total-1))
        base_name, item_paths = items[idx]
        
        img_p = item_paths.get("image")
        cn_p  = item_paths.get("cn")
        txt_p = item_paths.get("text")

        # Load image as tensor with proper format
        try:
            start_time = time.time()
            image = _tensor(img_p)
            cnimg = _tensor(cn_p)
            text  = txt_p.read_text("utf-8") if txt_p and txt_p.exists() else ""
            load_time = time.time() - start_time
            
            if debug_mode:
                if img_p: logging.info(f"[ShinyFullLoader] Loaded image: {img_p.name} in {load_time:.3f}s")
                if cn_p: logging.info(f"[ShinyFullLoader] Loaded CN image: {cn_p.name}")
                if txt_p: logging.info(f"[ShinyFullLoader] Loaded text: {txt_p.name}")

        except Exception as e:
            logging.error(f"[ShinyFullLoader] Load error: {e}")
            # Return red-tinted dummy on error
            image = _tensor(None)
            cnimg = _tensor(None)
            text = f"Error loading item: {str(e)}"

        # Determine a file for display name and final path output
        display_p = img_p or cn_p or txt_p
        display_name = display_p.name if display_p else base_name
        final_path = str(display_p) if display_p else str(folder / base_name)

        stats = f"{idx+1}/{total}"
        progress_pct = int((idx+1) / total * 100)
        
        if batch_mode:
            # Modern progress bar with better styling
            bar = f"""
            <div style='background: #2a2a2a; border-radius: 4px; padding: 8px; margin: 4px 0;'>
                <div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;'>
                    <span style='font-weight: bold; color: #fff;'>Batch Processing</span>
                    <span style='color: #aaa; font-size: 0.9em;'>{stats}</span>
                </div>
                <div style='background: #1a1a1a; border-radius: 2px; overflow: hidden; height: 6px;'>
                    <div style='background: linear-gradient(90deg, #4a9eff, #00d4ff); width: {progress_pct}%; height: 100%; transition: width 0.3s ease;'></div>
                </div>
                <div style='color: #ccc; font-size: 0.8em; margin-top: 4px; word-break: break-all;'>{display_name}</div>
                <div style='color: #888; font-size: 0.7em;'>Using Native ComfyUI API Queue</div>
            </div>
            """
            ui = {"markdown": [bar]}
        else:
            ui = {
                "markdown": [f"""
                <div style='background: #2a2a2a; border-radius: 4px; padding: 8px; margin: 4px 0;'>
                    <div style='font-weight: bold; color: #fff; margin-bottom: 4px;'>Single Mode</div>
                    <div style='color: #ccc; font-size: 0.9em; word-break: break-all;'>{display_name}</div>
                    <div style='color: #4a9eff; font-size: 0.8em; margin-top: 4px;'>{stats}</div>
                </div>
                """]
            }

        # Add image preview if an image or CN is available
        preview_p = img_p or cn_p
        if preview_p:
            ui["images"] = [_preview_json(preview_p)]

        # Skip the problematic async progress update - it's causing thread issues
        # No need for websocket progress - the UI elements above provide visual progress

        # auto-queue next frame in batch mode
        if batch_mode and idx < total-1:
            try:
                # Queue the next item synchronously using the API
                result = _queue_next_api(prompt, unique_id, idx+1, queue_front=queue_front)
                if result:
                    logging.info(f"[ShinyFullLoader] Next batch item queued successfully")
                else:
                    logging.warning(f"[ShinyFullLoader] Failed to queue next batch item")
            except Exception as e:
                logging.error(f"[ShinyFullLoader] Queue error: {e}")

        return {"ui": ui,
                "result": (image, cnimg, text,
                           idx+1, stats,
                           display_name, final_path)}

# -- registration (skip if package __init__.py already adds it) ------------
NODE_CLASS_MAPPINGS        = {"ShinyFullLoader": ShinyFullLoader}
NODE_DISPLAY_NAME_MAPPINGS = {"ShinyFullLoader": "Shiny Full Loader (Shiny)"}