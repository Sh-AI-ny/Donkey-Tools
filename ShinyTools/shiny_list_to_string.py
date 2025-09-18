class ShinyListToString:
    """
    ShinyListToString - Converts a Python list into a string, with items separated by a custom separator.
    Each item in the list becomes an element in the output string, joined by the separator.
    """
    CATEGORY = "ShinyTools"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text",)
    FUNCTION = "convert_list"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "input_list": ("LIST",),
                "separator": (
                    ["Newline", "Comma", "Comma and Space", "Semicolon", "Period", "Space"],
                    {"default": "Newline"},
                ),
            }
        }

    def convert_list(self, input_list, separator="Newline"):
        separator_map = {
            "Newline": "\n",
            "Comma": ",",
            "Comma and Space": ", ",
            "Semicolon": ";",
            "Period": ".",
            "Space": " ",
        }
        # Use provided separator, or default to newline if not in map
        actual_separator = separator_map.get(separator, "\n")
        
        # Convert all items in the list to strings before joining
        string_list = [str(item) for item in input_list]
        
        # Join the list items with the specified separator
        result_string = actual_separator.join(string_list)
        
        return (result_string,)

# Registration for ComfyUI
NODE_CLASS_MAPPINGS = {
    "ShinyListToString": ShinyListToString,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ShinyListToString": "Shiny List to String",
} 