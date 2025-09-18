import os
import traceback
import folder_paths

class ShinyTXT:
    """
    ShinyTXT - A node for saving text to files with various options
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        default_output = os.path.join(folder_paths.get_output_directory(), "txt")
        return {
            "required": {
                "text": ("STRING", {"multiline": True}),
                "filename": ("STRING", {"default": "output.txt"}),
                "save_mode": (["overwrite", "append"], {"default": "overwrite"}),
            },
            "optional": {
                "prefix": ("STRING", {"default": ""}),
                "suffix": ("STRING", {"default": ""}),
                "separate_with": ("STRING", {"default": "\n"}),
                "additional_text": ("STRING", {"multiline": True, "default": ""}),
                "output_path": ("STRING", {"default": default_output}),
                "preserve_extension": ("BOOLEAN", {"default": True, "label": "Preserve image extension in filename"}),
            }
        }
    
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("text", "file_path")
    FUNCTION = "save_text"
    CATEGORY = "ShinyTools"
    OUTPUT_NODE = True
    
    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")  # Always process this node
    
    def save_text(self, text, filename, save_mode, prefix="", suffix="", separate_with="\n", additional_text="", output_path="", preserve_extension=True):
        """
        Saves the provided text to a file with specified options.

        Args:
            text (str): The main text content to save.
            filename (str): The name of the file (e.g., "output.txt" or an image name like "image.png").
            save_mode (str): Either "overwrite" or "append".
            prefix (str, optional): Text to add before the main text.
            suffix (str, optional): Text to add after the main text.
            separate_with (str, optional): Separator used when appending or adding additional_text.
            additional_text (str, optional): Extra text to append after the main content.
            output_path (str, optional): The directory to save the file in. Defaults to ComfyUI output/txt.
            preserve_extension (bool, optional): If True, incorporate the input file's extension into the output filename.

        Returns:
            tuple: A tuple containing the final text saved (str) and the full file path (str).
                   Returns (error_message, "") on failure.
        """
        try:
            # Use default path if nothing provided
            if not output_path:
                output_path = os.path.join(folder_paths.get_output_directory(), "txt")
            
            # Process the filename to handle image extensions
            if preserve_extension and "." in filename and not filename.endswith(".txt"):
                # Split the filename and extension
                name_parts = filename.rsplit(".", 1)
                base_name = name_parts[0]
                extension = name_parts[1]
                
                # Create a new filename that includes the original extension
                filename = f"{base_name}_{extension}.txt"
            elif not filename.endswith(".txt"):
                # Just add .txt if it doesn't have it
                filename += ".txt"
            
            # Make sure the output directory exists
            os.makedirs(output_path, exist_ok=True)
            
            # Full path to file
            full_path = os.path.join(output_path, filename)
            
            # Prepare the content
            result_text = prefix + text + suffix
            if additional_text:
                result_text += separate_with + additional_text
            
            # Write the file
            if save_mode == "append" and os.path.exists(full_path):
                with open(full_path, "a", encoding="utf-8") as f:
                    # Add separator if file is not empty
                    if os.path.getsize(full_path) > 0:
                        f.write(separate_with)
                    f.write(result_text)
                print(f"ShinyTXT: Appended text to {full_path}")
            else:
                with open(full_path, "w", encoding="utf-8") as f:
                    f.write(result_text)
                print(f"ShinyTXT: Saved text to {full_path}")
            
            return (result_text, full_path)
            
        except Exception as e:
            error_msg = f"Error saving file: {str(e)}"
            print(f"ShinyTXT: {error_msg}")
            print(traceback.format_exc())
            return (error_msg, "") 