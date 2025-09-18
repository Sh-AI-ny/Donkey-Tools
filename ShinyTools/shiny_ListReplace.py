import re

class ShinyListReplace:
    """
    ShinyListReplace - Replace words or phrases in text based on a list.
    
    Takes a text input and performs multiple replacements based on:
    1. A list of words/phrases to find (one per line)
    2. A list of corresponding replacements (one per line)
    
    The first item in the find list is replaced with the first item in the replace list,
    the second item with the second, and so on.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True}),
                "find_list": ("STRING", {
                    "multiline": True, 
                    "default": "word1\nword2\nword3", 
                    "placeholder": "Enter words to find (one per line)"
                }),
                "replace_list": ("STRING", {
                    "multiline": True, 
                    "default": "replacement1\nreplacement2\nreplacement3", 
                    "placeholder": "Enter replacements (one per line)"
                }),
            },
            "optional": {
                "case_sensitive": ("BOOLEAN", {"default": True}),
                "use_regex": ("BOOLEAN", {"default": False}),
                "whole_word": ("BOOLEAN", {"default": False}),
            }
        }
    
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text",)
    FUNCTION = "replace_text"
    CATEGORY = "ShinyTools"
    
    def replace_text(self, text, find_list, replace_list, case_sensitive=True, use_regex=False, whole_word=False):
        """
        Replace words or phrases in input text according to the find/replace lists.
        
        Args:
            text: Input text to perform replacements on
            find_list: String with words to find (one per line)
            replace_list: String with replacements (one per line)
            case_sensitive: Whether to respect case when matching
            use_regex: Treat the find strings as regular expressions
            whole_word: Only replace whole words (not parts of words)
            
        Returns:
            The modified text after all replacements
        """
        # Split the lists by line
        find_items = [line.strip() for line in find_list.split('\n') if line.strip()]
        replace_items = [line.strip() for line in replace_list.split('\n')]
        
        # Ensure replace list is at least as long as find list
        while len(replace_items) < len(find_items):
            replace_items.append("")
            
        # Prepare result text
        result = text
        
        # Process each find/replace pair
        for i, find in enumerate(find_items):
            if i >= len(replace_items):
                break
                
            replace = replace_items[i]
            
            # Skip empty find strings
            if not find:
                continue
                
            # Apply the replacement based on options
            if use_regex:
                # Handle regex replacement
                try:
                    pattern = find if case_sensitive else f"(?i){find}"
                    result = re.sub(pattern, replace, result)
                except re.error as e:
                    print(f"ShinyListReplace: Invalid regex '{find}': {str(e)}")
                    continue
            else:
                # Handle plain text replacement
                if whole_word:
                    # Apply whole word matching using regex
                    try:
                        pattern = r'\b' + re.escape(find) + r'\b'
                        if not case_sensitive:
                            pattern = f"(?i){pattern}"
                        result = re.sub(pattern, replace, result)
                    except re.error as e:
                        print(f"ShinyListReplace: Error in whole word replacement for '{find}': {str(e)}")
                        continue
                else:
                    # Simple string replacement
                    if case_sensitive:
                        result = result.replace(find, replace)
                    else:
                        # Case-insensitive replacement using regex
                        try:
                            pattern = re.escape(find)
                            result = re.sub(f"(?i){pattern}", replace, result)
                        except re.error as e:
                            print(f"ShinyListReplace: Error in case-insensitive replacement for '{find}': {str(e)}")
                            continue
        
        return (result,) 