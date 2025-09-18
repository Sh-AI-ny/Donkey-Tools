class ShinyStringToList:
    """
    ShinyStringToList - Converts a multiline string into a list of strings.
    Each line in the input string becomes an item in the output list.
    """
    CATEGORY = "ShinyTools"
    RETURN_TYPES = ("LIST",)
    RETURN_NAMES = ("output_list",)
    FUNCTION = "convert_string"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True}),
                "remove_empty_lines": ("BOOLEAN", {"default": True}),
            }
        }

    def convert_string(self, text, remove_empty_lines=True):
        # Split the string into a list of lines
        lines = text.splitlines()
        
        # Optionally remove empty lines
        if remove_empty_lines:
            lines = [line.strip() for line in lines if line.strip()]
        else:
            lines = [line for line in lines]
            
        return (lines,)

# Registration for ComfyUI
NODE_CLASS_MAPPINGS = {
    "ShinyStringToList": ShinyStringToList,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ShinyStringToList": "Shiny String to List",
} 