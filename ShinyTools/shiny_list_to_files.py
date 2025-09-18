import os
import re
import traceback

import folder_paths

class ShinyListToFiles:
    """
    ShinyListToFiles - Saves each item from a list into its own separate .txt file.
    The filename is derived from the content of the list item.
    """
    CATEGORY = "ShinyTools"
    FUNCTION = "save_list_to_files"
    OUTPUT_NODE = True
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("saved_file_paths",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "input_list": ("LIST",),
                "output_path": ("STRING", {"default": "output/saved_lists"}),
            }
        }

    def sanitize_filename(self, text):
        """
        Sanitizes a string to be used as a valid filename.
        Removes invalid characters and shortens it if necessary.
        """
        # Remove invalid filename characters
        sanitized = re.sub(r'[\\/*?:"<>|]', "", text)
        # Replace spaces with nothing for a cleaner look
        sanitized = sanitized.replace(" ", "")
        # Limit length to avoid issues with long filenames
        sanitized = sanitized[:100]
        # If the name is empty after sanitizing, provide a default
        if not sanitized:
            return "empty_content"
        return sanitized

    def save_list_to_files(self, input_list, output_path="output/saved_lists"):
        """
        Saves each item from input_list to a separate .txt file.
        """
        saved_paths = []
        
        # Resolve the output directory
        if not os.path.isabs(output_path):
            # Place it inside the main ComfyUI output directory
            base_dir = folder_paths.get_output_directory()
            full_output_path = os.path.join(base_dir, output_path)
        else:
            full_output_path = output_path
        
        try:
            # Create the directory if it doesn't exist
            os.makedirs(full_output_path, exist_ok=True)

            for item in input_list:
                content = str(item)
                
                # Create a safe filename from the content
                base_filename = self.sanitize_filename(content)
                
                # Handle filename collisions
                counter = 1
                filename = f"{base_filename}.txt"
                filepath = os.path.join(full_output_path, filename)
                
                while os.path.exists(filepath):
                    filename = f"{base_filename}_{counter}.txt"
                    filepath = os.path.join(full_output_path, filename)
                    counter += 1
                
                # Save the content to the file
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(content)
                
                saved_paths.append(filepath)
            
            print(f"[ShinyListToFiles] Successfully saved {len(saved_paths)} files to {full_output_path}")

        except Exception as e:
            error_msg = f"Error saving list to files: {str(e)}"
            print(f"ShinyListToFiles: {error_msg}")
            print(traceback.format_exc())
            return (error_msg,)

        # Return all the saved paths as a single newline-separated string
        return ("\n".join(saved_paths),)

# Registration for ComfyUI
NODE_CLASS_MAPPINGS = {
    "ShinyListToFiles": ShinyListToFiles,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ShinyListToFiles": "Shiny List to Files",
} 