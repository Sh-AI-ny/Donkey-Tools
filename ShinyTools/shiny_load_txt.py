import os
import traceback
import folder_paths

class ShinyLoadTXT:
    """
    ShinyLoadTXT - A node for loading text from files.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        # Define base directories for selection
        directories = {
            "output": folder_paths.get_output_directory(),
            "input": folder_paths.get_input_directory(),
            "temp": folder_paths.get_temp_directory(),
            "custom": os.path.join(folder_paths.get_output_directory(), "shiny_txt") # Path for ShinyTXT outputs
        }
        # Ensure custom directory exists for selection consistency, though reading doesn't strictly need it
        os.makedirs(directories["custom"], exist_ok=True) 
        
        directory_keys = list(directories.keys())
        return {
            "required": {
                "directory": (directory_keys, {"default": "output"}),
                "file_path": ("STRING", {"default": "output.txt"}),
            }
        }
        
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text",)
    FUNCTION = "load_text"
    CATEGORY = "ShinyTools"
        
    def load_text(self, directory="output", file_path=""):
        """
        Loads text content from a specified file path relative to a base directory.
        """
        try:
            # Define base directories for path construction
            default_dirs = {
                "output": folder_paths.get_output_directory(),
                "input": folder_paths.get_input_directory(),
                "temp": folder_paths.get_temp_directory(),
                "custom": os.path.join(folder_paths.get_output_directory(), "shiny_txt")
            }
            
            # Validate chosen directory key
            if directory not in default_dirs:
                print(f"ShinyLoadTXT: Invalid directory key '{directory}', defaulting to 'output'")
                directory = "output"
            base_path = default_dirs[directory]

            print(f"ShinyLoadTXT: Attempting to load from '{directory}' directory ({base_path}): {file_path}")
            
            # Resolve full path (similar logic to ShinyFileCheck)
            full_path = file_path
            if not os.path.isabs(file_path):
                norm_relative_path = os.path.normpath(file_path)
                if norm_relative_path.startswith(".."):
                     print(f"ShinyLoadTXT: Warning - relative path starts with '..': {file_path}. Proceeding cautiously.")
                full_path = os.path.join(base_path, norm_relative_path)
            else: 
                full_path = os.path.normpath(file_path)

            print(f"ShinyLoadTXT: Resolved path: {full_path}")

            # Check if file exists and read it
            if os.path.isfile(full_path):
                with open(full_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                print(f"ShinyLoadTXT: Successfully loaded text from {full_path}")
                return (content,)
            else:
                error_msg = f"File not found at path: {full_path}"
                print(f"ShinyLoadTXT: {error_msg}")
                return (error_msg,) # Return error as string output
                
        except Exception as e:
            error_msg = f"Error loading file: {str(e)}"
            print(f"ShinyLoadTXT: {error_msg}")
            print(traceback.format_exc())
            return (error_msg,) # Return error as string output

