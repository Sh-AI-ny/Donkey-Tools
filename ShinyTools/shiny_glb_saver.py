import os
import trimesh
import json
from datetime import datetime

class ShinyGLBSaver:
    """
    ShinyGLBSaver saves a TRIMESH to an absolute path as a GLB file.
    Enhanced with validation, metadata, and better error handling.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "trimesh": ("TRIMESH",),
                "file_path": ("STRING", {
                    "forceInput": True,
                    "multiline": False
                })
            },
            "optional": {
                "overwrite": ("BOOLEAN", {"default": True}),
                "add_metadata": ("BOOLEAN", {"default": False}),
            }
        }
    
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("glb_path", "status_message")
    FUNCTION = "save_glb"
    CATEGORY = "shinytools/export"
    OUTPUT_NODE = True  # Mark as output node for UI
    
    def validate_trimesh(self, trimesh_obj):
        """Validate the trimesh object before saving."""
        if trimesh_obj is None:
            raise ValueError("Trimesh object is None")
        
        if not hasattr(trimesh_obj, 'export'):
            raise ValueError("Object does not appear to be a valid trimesh")
        
        # Check if mesh has vertices
        if hasattr(trimesh_obj, 'vertices') and len(trimesh_obj.vertices) == 0:
            raise ValueError("Trimesh has no vertices")
        
        return True
    
    def add_metadata_to_mesh(self, trimesh_obj):
        """Add metadata to the mesh if requested."""
        try:
            metadata = {
                "created_by": "ShinyTools GLB Saver",
                "creation_time": datetime.now().isoformat(),
                "vertex_count": len(trimesh_obj.vertices) if hasattr(trimesh_obj, 'vertices') else 0,
                "face_count": len(trimesh_obj.faces) if hasattr(trimesh_obj, 'faces') else 0,
            }
            
            # Add metadata to mesh extras if supported
            if hasattr(trimesh_obj, 'metadata'):
                trimesh_obj.metadata.update(metadata)
            
        except Exception as e:
            print(f"[ShinyGLBSaver] Warning: Could not add metadata: {e}")
    
    def save_glb(self, trimesh, file_path, overwrite=True, add_metadata=False):
        # Validate inputs
        if not file_path or file_path.strip() == "":
            raise ValueError("ShinyGLBSaver: 'file_path' must be specified.")
        
        # Validate trimesh object
        self.validate_trimesh(trimesh)
        
        # Process file path
        file_path = file_path.strip()
        if not file_path.lower().endswith(".glb"):
            file_path = file_path + ".glb"
        
        file_path = os.path.normpath(file_path)
        
        # Check if file exists and handle overwrite
        if os.path.exists(file_path) and not overwrite:
            # Generate unique filename
            base_path, ext = os.path.splitext(file_path)
            counter = 1
            while os.path.exists(f"{base_path}_{counter}{ext}"):
                counter += 1
            file_path = f"{base_path}_{counter}{ext}"
        
        # Create target directory
        directory = os.path.dirname(file_path)
        if directory:
            try:
                os.makedirs(directory, exist_ok=True)
            except PermissionError:
                raise PermissionError(f"No permission to create directory: {directory}")
            except Exception as e:
                raise RuntimeError(f"Failed to create directory '{directory}': {e}")
        
        # Add metadata if requested
        if add_metadata:
            self.add_metadata_to_mesh(trimesh)
        
        # Export the mesh
        try:
            trimesh.export(file_path)
            
            # Verify the file was created and has content
            if not os.path.exists(file_path):
                raise RuntimeError("File was not created successfully")
            
            file_size = os.path.getsize(file_path)
            if file_size == 0:
                raise RuntimeError("Created file is empty")
            
            # Create status message
            status_msg = f"✓ GLB saved successfully to: {file_path} ({file_size:,} bytes)"
            if add_metadata:
                status_msg += " [with metadata]"
            
            print(f"[ShinyGLBSaver] {status_msg}")
            
        except Exception as e:
            error_msg = f"Failed to save mesh to '{file_path}': {str(e)}"
            print(f"[ShinyGLBSaver] ERROR: {error_msg}")
            raise RuntimeError(error_msg)
        
        return (file_path, status_msg)

# Optional: Add a companion info/preview node
class ShinyGLBInfo:
    """
    Companion node to display information about a saved GLB file.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "glb_path": ("STRING", {"forceInput": True}),
            }
        }
    
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("info_text",)
    FUNCTION = "get_glb_info"
    CATEGORY = "shinytools/export"
    
    def get_glb_info(self, glb_path):
        if not os.path.exists(glb_path):
            return ("File not found",)
        
        try:
            # Load the GLB to get mesh info
            mesh = trimesh.load(glb_path)
            file_size = os.path.getsize(glb_path)
            mod_time = datetime.fromtimestamp(os.path.getmtime(glb_path))
            
            info_lines = [
                f"📁 File: {os.path.basename(glb_path)}",
                f"📏 Size: {file_size:,} bytes",
                f"🕒 Modified: {mod_time.strftime('%Y-%m-%d %H:%M:%S')}",
            ]
            
            if hasattr(mesh, 'vertices'):
                info_lines.append(f"🔺 Vertices: {len(mesh.vertices):,}")
            if hasattr(mesh, 'faces'):
                info_lines.append(f"🔻 Faces: {len(mesh.faces):,}")
            if hasattr(mesh, 'bounds'):
                bounds = mesh.bounds
                size = bounds[1] - bounds[0]
                info_lines.append(f"📐 Dimensions: {size[0]:.2f} × {size[1]:.2f} × {size[2]:.2f}")
            
            return ("\n".join(info_lines),)
            
        except Exception as e:
            return (f"Error reading GLB: {str(e)}",)