# shiny_latent_blending.py

import torch
import math
import traceback
from typing import Tuple, Union, List, Dict, Any, Optional

class ShinyLatentBlending:
    """
    ShinyLatentBlending - Blend latent spaces using various methods
    
    Implements different blending techniques for latent spaces, including:
    - Linear interpolation (lerp)
    - Spherical linear interpolation (slerp)
    - Additive blending
    
    Can be used to blend image latents with noise or two different image latents.
    """
    
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "latent1": ("LATENT", {"description": "First latent (typically image latent)"}),
                "latent2": ("LATENT", {"description": "Second latent (typically noise latent)"}),
                "blend_mode": (["lerp", "slerp", "add"], {"default": "lerp"}),
                "alpha": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.01, "display": "slider"}),
            },
            "optional": {
                "normalize_inputs": ("BOOLEAN", {"default": False, "description": "Normalize latents before blending (important for slerp)"}),
                "preserve_magnitude": ("BOOLEAN", {"default": True, "description": "Preserve magnitude of first latent"})
            }
        }
    
    RETURN_TYPES = ("LATENT",)
    RETURN_NAMES = ("blended_latent",)
    FUNCTION = "blend_latents"
    CATEGORY = "ShinyTools"
    
    def blend_latents(self, latent1, latent2, blend_mode="lerp", alpha=0.5, 
                     normalize_inputs=False, preserve_magnitude=True):
        try:
            # Extract latent tensors
            z1 = latent1["samples"]
            z2 = latent2["samples"]
            
            # Ensure latent dimensions match
            if z1.shape != z2.shape:
                print(f"ShinyLatentBlending: Warning - Latent shapes don't match: {z1.shape} vs {z2.shape}")
                # Attempt to match dimensions (only if same batch size)
                if z1.shape[0] == z2.shape[0]:
                    # Use only what can be used from both
                    min_dim1 = min(z1.shape[1], z2.shape[1])
                    min_dim2 = min(z1.shape[2], z2.shape[2])
                    min_dim3 = min(z1.shape[3], z2.shape[3])
                    z1 = z1[:, :min_dim1, :min_dim2, :min_dim3]
                    z2 = z2[:, :min_dim1, :min_dim2, :min_dim3]
                    print(f"ShinyLatentBlending: Adjusted to common shape: {z1.shape}")
                else:
                    raise ValueError(f"Batch size mismatch: {z1.shape[0]} vs {z2.shape[0]}")
            
            # Normalize inputs if requested
            if normalize_inputs:
                if blend_mode == "slerp":
                    # For slerp, we need to normalize across the channel dimension
                    # Store original magnitudes if we need to preserve them
                    if preserve_magnitude:
                        z1_mag = torch.norm(z1, dim=1, keepdim=True)
                    
                    # Normalize
                    z1 = z1 / torch.norm(z1, dim=1, keepdim=True)
                    z2 = z2 / torch.norm(z2, dim=1, keepdim=True)
                else:
                    # For other blend modes, simple normalization 
                    if preserve_magnitude:
                        z1_mag = torch.abs(z1).mean()
                    # Normalize to similar scales
                    z1_mean, z1_std = torch.mean(z1), torch.std(z1)
                    z2_mean, z2_std = torch.mean(z2), torch.std(z2)
                    z1 = (z1 - z1_mean) / z1_std
                    z2 = (z2 - z2_mean) / z2_std
            
            # Perform blending based on selected mode
            if blend_mode == "lerp":
                # Linear interpolation
                blended = (1 - alpha) * z1 + alpha * z2
                
            elif blend_mode == "slerp":
                # Spherical linear interpolation
                # Calculate dot product between normalized vectors
                if not normalize_inputs:
                    # If we haven't normalized earlier, do it here for slerp only
                    z1_norm = z1 / torch.norm(z1, dim=1, keepdim=True)
                    z2_norm = z2 / torch.norm(z2, dim=1, keepdim=True)
                    if preserve_magnitude:
                        z1_mag = torch.norm(z1, dim=1, keepdim=True)
                else:
                    z1_norm, z2_norm = z1, z2
                
                # Reshape tensors for dot product
                b, c, h, w = z1_norm.shape
                z1_flat = z1_norm.reshape(b, c, -1)
                z2_flat = z2_norm.reshape(b, c, -1)
                
                # Calculate dot product
                dot_products = torch.sum(z1_flat * z2_flat, dim=1)
                
                # Clamp dot products to valid range for arccos
                dot_products = torch.clamp(dot_products, -1.0, 1.0)
                
                # Calculate omega (angle between vectors)
                omega = torch.acos(dot_products)
                
                # Handle case where vectors are nearly parallel
                sin_omega = torch.sin(omega)
                mask = sin_omega.abs() >= 1e-6  # Threshold for numerical stability
                
                # Apply slerp formula where applicable
                blended_flat = torch.zeros_like(z1_flat)
                
                # For points where sin_omega is small, fall back to linear interpolation
                linear_mask = ~mask
                if linear_mask.any():
                    blended_flat[:, :, linear_mask] = (1 - alpha) * z1_flat[:, :, linear_mask] + alpha * z2_flat[:, :, linear_mask]
                
                # For other points, use full slerp formula
                if mask.any():
                    factor1 = torch.sin((1 - alpha) * omega[:, :, mask]) / sin_omega[:, :, mask]
                    factor2 = torch.sin(alpha * omega[:, :, mask]) / sin_omega[:, :, mask]
                    blended_flat[:, :, mask] = factor1 * z1_flat[:, :, mask] + factor2 * z2_flat[:, :, mask]
                
                # Reshape back to original shape
                blended = blended_flat.reshape(z1_norm.shape)
                
                # Restore original magnitude if requested
                if preserve_magnitude:
                    blended = blended * z1_mag
                
            elif blend_mode == "add":
                # Simple addition with scaling
                blended = z1 + alpha * z2
                
                # Normalize result to maintain reasonable values
                blended_mean, blended_std = torch.mean(blended), torch.std(blended)
                z1_mean, z1_std = torch.mean(z1), torch.std(z1)
                blended = (blended - blended_mean) / blended_std * z1_std + z1_mean
            
            else:
                raise ValueError(f"Unknown blend mode: {blend_mode}")
            
            # Return result with the same metadata
            result = latent1.copy()
            result["samples"] = blended
            
            print(f"ShinyLatentBlending: Blended latents using {blend_mode} with alpha={alpha}")
            return (result,)
            
        except Exception as e:
            print(f"!!! ShinyLatentBlending ERROR: {str(e)} !!!")
            print(traceback.format_exc())
            # Return input on error
            return (latent1,) 