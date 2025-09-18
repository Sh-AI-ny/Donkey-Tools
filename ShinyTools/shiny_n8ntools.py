import json
import datetime
import numpy as np
from PIL import Image
import base64
import io
import os
import uuid
import time

class ShinyN8nConverter:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "label": ("STRING", {"default": "data"}),
            },
            "optional": {
                "text": ("STRING", {"default": ""}),
                "number": ("FLOAT", {"default": 0.0}),
                "integer": ("INT", {"default": 0}),
                "image": ("IMAGE",),
                "mask": ("MASK",),
                "latent": ("LATENT",),
                "timestamp": (["yes", "no"], {"default": "no"}),
                "shared_folder": ("STRING", {"default": "/shared_workspace/n8n_bridge"}),
            }
        }
    
    RETURN_TYPES = ("STRING",)
    FUNCTION = "convert_to_json"
    CATEGORY = "ShinyTools/n8n"
    
    def convert_to_json(self, label, text="", number=0.0, integer=0, image=None, mask=None, latent=None, timestamp="no", shared_folder="/shared_workspace/n8n_bridge"):
        """Convert various input types to a JSON object that can be sent to n8n"""
        data = {}
        
        # Create the shared folder if it doesn't exist
        os.makedirs(shared_folder, exist_ok=True)
        
        # Generate a unique subfolder for this run
        run_id = f"{int(time.time())}_{uuid.uuid4().hex[:8]}"
        run_folder = os.path.join(shared_folder, run_id)
        os.makedirs(run_folder, exist_ok=True)
        
        # Add the inputs that were provided
        if text != "":
            data[f"{label}_text"] = text
            
        if number != 0.0:
            data[f"{label}_number"] = float(number)
            
        if integer != 0:
            data[f"{label}_integer"] = int(integer)
            
        # Handle image - save to file instead of base64
        if image is not None:
            try:
                # Convert the first image tensor to a PIL Image
                i = 255. * image[0].cpu().numpy()
                img = Image.fromarray(np.clip(i, 0, 255).astype(np.uint8))
                
                # Save to file in the shared folder
                img_filename = f"image_{uuid.uuid4().hex[:8]}.png"
                img_path = os.path.join(run_folder, img_filename)
                img.save(img_path)
                
                # Store the path in the data
                data[f"{label}_image_path"] = img_path
                data[f"{label}_image_filename"] = img_filename
                data[f"{label}_image_folder"] = run_folder
                
                # Also include dimensions for reference
                data[f"{label}_image_dimensions"] = {
                    "width": img.width,
                    "height": img.height
                }
            except Exception as e:
                data[f"{label}_image_error"] = str(e)
        
        # Handle mask - save to file
        if mask is not None:
            try:
                # Convert mask to image
                m = 255. * mask.cpu().numpy()
                mask_img = Image.fromarray(np.clip(m, 0, 255).astype(np.uint8))
                
                # Save to file in the shared folder
                mask_filename = f"mask_{uuid.uuid4().hex[:8]}.png"
                mask_path = os.path.join(run_folder, mask_filename)
                mask_img.save(mask_path)
                
                # Store the path in the data
                data[f"{label}_mask_path"] = mask_path
                data[f"{label}_mask_filename"] = mask_filename
                data[f"{label}_mask_folder"] = run_folder
            except Exception as e:
                data[f"{label}_mask_error"] = str(e)
        
        # Handle latent if provided (just convert to serializable format)
        if latent is not None:
            try:
                # Just store the shape information
                data[f"{label}_latent_info"] = {
                    "shape": str(latent["samples"].shape),
                    "type": "latent_samples"
                }
            except Exception as e:
                data[f"{label}_latent_error"] = str(e)
        
        # Add timestamp if requested
        if timestamp == "yes":
            data["timestamp"] = datetime.datetime.now().isoformat()
        
        # Add folder info for easy access in n8n
        data["shared_folder"] = shared_folder
        data["run_folder"] = run_folder
        data["run_id"] = run_id
        
        # Wrap data in a container object to ensure it's treated as a single entity in n8n
        wrapper = {
            "comfyui_data": data,
            "type": "comfyui_to_n8n"
        }
        
        # Convert to JSON string
        return (json.dumps(wrapper),)


class ShinyJsonParser:
    """Recommends JSON parsing code for n8n for improved compatibility"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
        }
    
    RETURN_TYPES = ("STRING",)
    FUNCTION = "get_parser_code"
    CATEGORY = "ShinyTools/n8n"
    
    def get_parser_code(self):
        # This function just returns a template code for n8n Function node
        code = """
// For your n8n Function Node:
// This properly parses the JSON from ComfyUI and converts it to a usable object

// Get the input data as a JSON string
const jsonString = items[0].json;

// Handle different possible formats
let data;
try {
  // If the input is already parsed JSON
  if (typeof jsonString === 'object') {
    data = jsonString;
  } 
  // If it's a JSON string
  else if (typeof jsonString === 'string') {
    data = JSON.parse(jsonString);
  }
  // If it's something else, try to stringify then parse
  else {
    data = JSON.parse(JSON.stringify(jsonString));
  }
  
  // If we have a comfyui_data wrapper, extract it
  if (data.comfyui_data) {
    data = data.comfyui_data;
  }
  
  // Return the parsed data
  return [{json: data}];
} catch (error) {
  // If parsing fails, return error information
  return [{
    json: {
      error: "Failed to parse JSON",
      message: error.message,
      original: jsonString
    }
  }];
}
"""
        return (code,)


class ShinyImageHelper:
    """Provides helper code for using image paths in n8n"""
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {},
        }
    
    RETURN_TYPES = ("STRING",)
    FUNCTION = "get_image_helper_code"
    CATEGORY = "ShinyTools/n8n"
    
    def get_image_helper_code(self):
        # This function returns template code for handling images in n8n
        code = """
// For your n8n Function Node:
// This helps process image paths from ComfyUI

// Get the data from previous node (expected to be parsed JSON)
const data = items[0].json;

// Check if we have image paths
const hasImage = data.data_image_path || Object.keys(data).some(key => key.includes('image_path'));

if (hasImage) {
  // Get the image path - adjust the key as needed to match your data
  const imagePath = data.data_image_path || Object.keys(data)
    .find(key => key.includes('image_path'))
    .map(key => data[key])
    .filter(Boolean)[0];
    
  // Extract additional image info if available
  const imageInfo = {
    path: imagePath,
    folder: data.run_folder || '',
    filename: data.data_image_filename || '',
    dimensions: data.data_image_dimensions || {}
  };
  
  // Add the image info to the output
  return [{
    json: {
      ...data,
      processedImage: imageInfo
    }
  }];
} else {
  // Just return the original data if no image path found
  return [{json: data}];
}
"""
        return (code,)

# Node class mappings
NODE_CLASS_MAPPINGS = {
    "ShinyN8nConverter": ShinyN8nConverter,
    "ShinyJsonParser": ShinyJsonParser,
    "ShinyImageHelper": ShinyImageHelper
}

# Node display name mappings
NODE_DISPLAY_NAME_MAPPINGS = {
    "ShinyN8nConverter": "Shiny n8n Converter",
    "ShinyJsonParser": "n8n JSON Parser Helper",
    "ShinyImageHelper": "n8n Image Helper"
} 