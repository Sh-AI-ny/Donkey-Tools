class ShinyLinuxPath:
    """
    ShinyLinuxPath - Converts Windows-style paths (\\) to Linux-style paths (/).
    Paste a Windows path and get a Linux-compatible path as output.
    """

    CATEGORY = "ShinyTools"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("linux_path",)
    FUNCTION = "convert_path"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "windows_path": ("STRING", {"multiline": False, "placeholder": "Paste Windows path here"}),
            }
        }

    def convert_path(self, windows_path: str):
        # Replace backslashes with forward slashes
        linux_path = windows_path.replace("\\", "/")
        
        # Add leading slash if not present
        if not linux_path.startswith("/"):
            linux_path = "/" + linux_path
            
        return (linux_path,)

# Registration for ComfyUI
NODE_CLASS_MAPPINGS = {
    "ShinyLinuxPath": ShinyLinuxPath,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ShinyLinuxPath": "Shiny Linux Path Converter",
} 