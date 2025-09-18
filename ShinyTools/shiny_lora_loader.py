# shiny_lora_loader.py  –  ShinyTools
# ---------------------------------------------------------------------------
# One node, two modes:
#   • Connect MODEL (+ optional CLIP)  → acts like normal LoRA loader.
#   • Leave MODEL & CLIP empty         → returns None for them, but still
#     outputs civitai_tags_list, meta_tags_list, lora_name and preview.
# ---------------------------------------------------------------------------
import os, json, hashlib, shutil, requests
import folder_paths
from nodes import LoraLoader

# ╭── helpers ───────────────────────────────────────────────────────────────╮
def _sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(8192), b""):
            h.update(b)
    return h.hexdigest()

def _json(path, data=None):
    if data is None:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def _civitai_by_hash(h):
    try:
        r = requests.get(f"https://civitai.com/api/v1/model-versions/by-hash/{h}",
                         timeout=10)
        return r.json() if r.status_code == 200 else None
    except Exception as e:
        print("[ShinyLoRA] civitai:", e); return None

def civitai_tags(lora_file, force):
    cache = _json("./loras_tags.json") or {}
    if not force and lora_file in cache:
        return cache[lora_file]

    fp = folder_paths.get_full_path("loras", lora_file)
    tags = []
    if fp:
        info = _civitai_by_hash(_sha256(fp))
        tags = info.get("trainedWords", []) if info else []
    cache[lora_file] = tags
    _json("./loras_tags.json", cache)
    return tags

def meta_tags(lora_file):
    fp = folder_paths.get_full_path("loras", lora_file)
    if not fp: return []
    with open(fp, "rb") as f:
        sz = int.from_bytes(f.read(8), "little")
        if sz <= 0: return []
        meta = json.loads(f.read(sz)).get("__metadata__")
    if not meta or "ss_tag_frequency" not in meta: return []
    freq = json.loads(meta["ss_tag_frequency"])
    agg = {}
    for ds in freq.values():
        for t, c in ds.items():
            agg[t.strip()] = agg.get(t.strip(), 0) + c
    return [t for t, _ in sorted(agg.items(), key=lambda kv: kv[1], reverse=True)]

def _append_if_empty(lst, lora_file, enabled):
    return lst if (lst or not enabled) else \
           [os.path.splitext(os.path.basename(lora_file))[0]]

_EXTS = ("png", "jpg", "jpeg", "gif")
def _find_preview(lora_file):
    base = folder_paths.get_full_path("loras", lora_file)
    if not base: return None
    stem = os.path.splitext(base)[0]
    for suf in ("", ".preview"):
        for ext in _EXTS:
            cand = f"{stem}{suf}.{ext}"
            if os.path.isfile(cand): return cand
    return None
def _copy_to_temp(src):
    tdir = os.path.join(folder_paths.get_temp_directory(), "lora_preview")
    os.makedirs(tdir, exist_ok=True)
    dst = os.path.join(tdir, os.path.basename(src))
    shutil.copyfile(src, dst)
    return os.path.basename(dst)
# ╰──────────────────────────────────────────────────────────────────────────╯


class ShinyLoraLoader(LoraLoader):
    CATEGORY = "ShinyTools"
    RETURN_TYPES = ("MODEL", "CLIP", "LIST", "LIST", "STRING")
    RETURN_NAMES = ("MODEL", "CLIP",
                    "civitai_tags_list", "meta_tags_list", "lora_name")

    # ---------------- UI sockets ------------------------------------------
    @classmethod
    def INPUT_TYPES(cls):
        ui = super().INPUT_TYPES()

        # move MODEL & CLIP to optional
        model_socket = ui["required"].pop("model")
        clip_socket  = ui["required"].pop("clip")
        ui.setdefault("optional", {})
        ui["optional"]["model"] = model_socket
        ui["optional"]["clip"]  = clip_socket

        # add flags
        ui["required"].update({
            "force_fetch": ("BOOLEAN", {"default": False}),
            "append_loraname_if_empty": ("BOOLEAN", {"default": False}),
        })
        return ui

    # ---------------- core -------------------------------------------------
    def load_lora(
        self,
        lora_name,                # required 1
        strength_model,           # required 2
        strength_clip,            # required 3
        force_fetch,              # required 4
        append_loraname_if_empty, # required 5
        model=None,               # optional
        clip=None,                # optional
        **kw,
    ):
        # run base loader only if a model is supplied
        if model is not None:
            model, clip = super().load_lora(
                model=model, lora_name=lora_name,
                strength_model=strength_model,
                strength_clip=strength_clip,
                clip=clip, **kw
            )

        # tag extraction
        civ  = civitai_tags(lora_name, force_fetch)
        meta = meta_tags(lora_name)
        if append_loraname_if_empty:
            civ  = _append_if_empty(civ,  lora_name, True)
            meta = _append_if_empty(meta, lora_name, True)

        clean = os.path.splitext(lora_name)[0]

        # preview
        prev = _find_preview(lora_name)
        if prev:
            fname = _copy_to_temp(prev)
            return {
                "ui": {"images": [{
                    "filename": fname,
                    "subfolder": "lora_preview",
                    "type": "temp"
                }]},
                "result": (model, clip, civ, meta, clean)
            }

        return model, clip, civ, meta, clean


# Register with ComfyUI
NODE_CLASS_MAPPINGS        = {"LoraLoader|shiny": ShinyLoraLoader}
NODE_DISPLAY_NAME_MAPPINGS = {"LoraLoader|shiny": "Shiny Lora Loader 🏵️"}
