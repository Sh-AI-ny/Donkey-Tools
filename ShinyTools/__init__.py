import importlib.util
import sys

from .shiny_txt import ShinyTXT
from .shiny_load_txt import ShinyLoadTXT
from .shiny_latent_blending import ShinyLatentBlending
from .shiny_full_loader import ShinyFullLoader
from .shiny_previewer import ShinyPreviewer
from .shiny_common_words import ShinyCommonWords
from .shiny_smart_imageloader import ShinySmartImageLoader
from .shiny_lora_loader import ShinyLoraLoader
from .shiny_raw import ShinyRAW
from .shiny_shadow_highlight import ShinyShadowHighlight
from .shiny_surface_blur import ShinySurfaceBlur
from .shiny_ListReplace import ShinyListReplace
from .shiny_LinuxPath import ShinyLinuxPath
from .shiny_n8ntools import ShinyN8nConverter, ShinyJsonParser, ShinyImageHelper
from .shiny_simplesaver import ShinySimpleSaver
from .shiny_imagewebloader import ShinyImageWebLoader
from .shiny_list_to_string import ShinyListToString
from .shiny_list_to_files import ShinyListToFiles
from .shiny_string_to_list import ShinyStringToList
from .shiny_slack_public_exposer import ShinySlackPublicExposer
from .shiny_glb_saver import ShinyGLBSaver, ShinyGLBInfo
from .shiny_padding import ShinyPadding
from .shiny_border import ShinyBorder

# Import server module
from . import server

# Explicitly define web directory for ComfyUI to find our JavaScript files
WEB_DIRECTORY = "./web"

# Try to import ShinyMultiSaver, but don't let it break the entire module
try:
    from .shiny_multisaver import ShinyMultiSaver
    HAS_MULTISAVER = True
except Exception as e:
    print(f"[ShinyTools] Error loading ShinyMultiSaver - {str(e)}")
    HAS_MULTISAVER = False

# Define nodes to be added to the ComfyUI registry
NODE_CLASS_MAPPINGS = {
    "ShinyTXT": ShinyTXT,
    "ShinyLoadTXT": ShinyLoadTXT,
    "ShinyLatentBlending": ShinyLatentBlending,
    "ShinyFullLoader": ShinyFullLoader,
    "ShinyPreviewer": ShinyPreviewer,
    "ShinyCommonWords": ShinyCommonWords,
    "ShinySmartImageLoader": ShinySmartImageLoader,
    "ShinyLoraLoader": ShinyLoraLoader,
    "ShinyRAW": ShinyRAW,
    "ShinyShadowHighlight": ShinyShadowHighlight,
    "ShinySurfaceBlur": ShinySurfaceBlur,
    "ShinyListReplace": ShinyListReplace,
    "ShinyLinuxPath": ShinyLinuxPath,
    "ShinyN8nConverter": ShinyN8nConverter,
    "ShinyJsonParser": ShinyJsonParser,
    "ShinyImageHelper": ShinyImageHelper,
    "ShinySimpleSaver": ShinySimpleSaver,
    "ShinyImageWebLoader": ShinyImageWebLoader,
    "ShinyListToString": ShinyListToString,
    "ShinyListToFiles": ShinyListToFiles,
    "ShinyStringToList": ShinyStringToList,
    "ShinySlackPublicExposer": ShinySlackPublicExposer,
    "ShinyGLBSaver": ShinyGLBSaver,
    "ShinyGLBInfo": ShinyGLBInfo,
    "ShinyPadding": ShinyPadding,
    "ShinyBorder": ShinyBorder,
}

# Add ShinyMultiSaver only if successfully imported
if HAS_MULTISAVER:
    NODE_CLASS_MAPPINGS["ShinyMultiSaver"] = ShinyMultiSaver

# Optional display name mapping
NODE_DISPLAY_NAME_MAPPINGS = {
    "ShinyTXT": "Shiny Text Saver",
    "ShinyLoadTXT": "Shiny Text Loader",
    "ShinyLatentBlending": "Latent Blending (Shiny)",
    "ShinyFullLoader": "Shiny Full Loader (Shiny)",
    "ShinyPreviewer": "Shiny Previewer (Shiny)",
    "ShinyCommonWords": "Shiny Common Words",
    "ShinySmartImageLoader": "Shiny Smart Image Loader",
    "ShinyLoraLoader": "Shiny Lora Loader",
    "ShinyRAW": "Shiny RAW",
    "ShinyShadowHighlight": "Shiny Shadow/Highlight",
    "ShinySurfaceBlur": "Shiny Surface Blur",
    "ShinyListReplace": "Shiny List Replace",
    "ShinyLinuxPath": "Shiny Linux Path Converter",
    "ShinyN8nConverter": "Shiny n8n Converter",
    "ShinyJsonParser": "n8n JSON Parser Helper",
    "ShinyImageHelper": "n8n Image Helper",
    "ShinySimpleSaver": "Shiny Simple Saver",
    "ShinyImageWebLoader": "Shiny Image Web Loader",
    "ShinyListToString": "Shiny List to String",
    "ShinyListToFiles": "Shiny List to Files",
    "ShinyStringToList": "Shiny String to List",
    "ShinySlackPublicExposer": "Shiny Slack Public Exposur",
    "ShinyGLBSaver": "Shiny GLB Saver",
    "ShinyGLBInfo": "Shiny GLB Info", 
    "ShinyPadding": "Shiny Padding",
    "ShinyBorder": "Shiny Border",
}

# Add ShinyMultiSaver display name only if successfully imported
if HAS_MULTISAVER:
    NODE_DISPLAY_NAME_MAPPINGS["ShinyMultiSaver"] = "Shiny Multi-Saver"

print("[ShinyTools] Registering nodes:", list(NODE_CLASS_MAPPINGS.keys()))

# Make sure the variables are exposed for ComfyUI to register the nodes
__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS', 'WEB_DIRECTORY']