import numpy as np
import cv2
import torch
import comfy.utils

class ShinyShadowHighlight:
    """
    Shiny Shadow/Highlight - Advanced image adjustment tool with slider UI.
    
    This node enhances shadows and highlights in images with clearly labeled sliders:
    
    - shadow_amount - Controls shadow recovery (0.0-1.0)
    - shadow_tone - Controls shadow tone range (0.0-1.0)
    - shadow_radius - Controls shadow area size (1-100)
    - highlight_amount - Controls highlight recovery (0.0-1.0)
    - highlight_tone - Controls highlight tone range (0.0-1.0)
    - highlight_radius - Controls highlight area size (1-100)
    - color_control - Adjusts color saturation (-1.0-1.0)
    - clarity_amount - Controls local contrast (-100.0-100.0)
    - clarity_radius - Controls clarity detail size (1-200)
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "enable_clarity": ("BOOLEAN", {"default": True}),
            },
            "optional": {
                # Shadow parameters
                "shadow_amount": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.01, "display": "slider"}),
                "shadow_tone": ("FLOAT", {"default": 0.3, "min": 0.0, "max": 1.0, "step": 0.01, "display": "slider"}),
                "shadow_radius": ("FLOAT", {"default": 10.0, "min": 1.0, "max": 100.0, "step": 1.0, "display": "slider"}),
                # Highlight parameters
                "highlight_amount": ("FLOAT", {"default": 0.5, "min": 0.0, "max": 1.0, "step": 0.01, "display": "slider"}),
                "highlight_tone": ("FLOAT", {"default": 0.3, "min": 0.0, "max": 1.0, "step": 0.01, "display": "slider"}),
                "highlight_radius": ("FLOAT", {"default": 10.0, "min": 1.0, "max": 100.0, "step": 1.0, "display": "slider"}),
                # Color and clarity
                "color_control": ("FLOAT", {"default": 0.2, "min": -1.0, "max": 1.0, "step": 0.01, "display": "slider"}),
                "clarity_amount": ("FLOAT", {"default": 30.0, "min": -100.0, "max": 100.0, "step": 1.0, "display": "slider"}),
                "clarity_radius": ("FLOAT", {"default": 50.0, "min": 1.0, "max": 200.0, "step": 1.0, "display": "slider"}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "apply_shadow_highlight"
    CATEGORY = "ShinyTools"

    def apply_shadow_highlight(self, image, enable_clarity, **kwargs):
        """Apply shadow/highlight effect using slider parameters"""
        # Convert from torch tensor to numpy array
        img = 255. * image.cpu().numpy()
        
        # Extract parameters from sliders using simplified names
        shadow_amount_percent = kwargs.get("shadow_amount", 0.5)
        shadow_tone_percent = kwargs.get("shadow_tone", 0.3)
        shadow_radius = int(kwargs.get("shadow_radius", 10.0))
        highlight_amount_percent = kwargs.get("highlight_amount", 0.5)
        highlight_tone_percent = kwargs.get("highlight_tone", 0.3)
        highlight_radius = int(kwargs.get("highlight_radius", 10.0))
        color_percent = kwargs.get("color_control", 0.2)
        clarity_amount = kwargs.get("clarity_amount", 30.0)
        clarity_radius = int(kwargs.get("clarity_radius", 50.0))
        
        # Print parameter values for debugging
        print(f"[ShinyShadowHighlight] Parameters: "
              f"shadow={shadow_amount_percent:.2f}/{shadow_tone_percent:.2f}/{shadow_radius}, "
              f"highlight={highlight_amount_percent:.2f}/{highlight_tone_percent:.2f}/{highlight_radius}, "
              f"color={color_percent:.2f}, clarity={clarity_amount:.2f}/{clarity_radius}")
        
        batch_size, height, width, channels = img.shape
        result = []
        
        for b in range(batch_size):
            # Process each image in the batch
            img_processed = self.correction(
                img[b],
                shadow_amount_percent, shadow_tone_percent, shadow_radius,
                highlight_amount_percent, highlight_tone_percent, highlight_radius,
                color_percent, clarity_amount, clarity_radius, enable_clarity
            )
            result.append(img_processed)
        
        # Convert back to torch tensor
        result_tensor = torch.from_numpy(np.array(result).astype(np.float32) / 255.0)
        return (result_tensor,)
    
    def correction(self, img, shadow_amount_percent, shadow_tone_percent, shadow_radius,
                 highlight_amount_percent, highlight_tone_percent, highlight_radius,
                 color_percent, clarity_amount, clarity_radius, enable_clarity):
        """
        Image Shadow / Highlight Correction with optional Clarity adjustment.
        Similar to Photoshop/GIMP's Shadow/Highlight tool plus Lightroom's Clarity.
        
        :param img: input RGB image numpy array of shape (height, width, 3)
        :param shadow_amount_percent [0.0 ~ 1.0]: Controls how much of a correction to make for shadows.
        :param shadow_tone_percent [0.0 ~ 1.0]: Controls the range of tones in the shadows that are modified.
        :param shadow_radius [>0]: Controls the size of the local neighborhood around each pixel for shadows
        :param highlight_amount_percent [0.0 ~ 1.0]: Controls how much of a correction to make for highlights.
        :param highlight_tone_percent [0.0 ~ 1.0]: Controls the range of tones in the highlights that are modified.
        :param highlight_radius [>0]: Controls the size of the local neighborhood around each pixel for highlights
        :param color_percent [-1.0 ~ 1.0]: Controls color saturation adjustment
        :param clarity_amount [-100.0 ~ 100.0]: Controls the amount of local contrast enhancement
        :param clarity_radius [1 ~ 200]: Controls the radius for the clarity effect
        :param enable_clarity: Whether to apply the clarity effect
        :return: Processed image
        """
        shadow_tone = shadow_tone_percent * 255
        highlight_tone = 255 - highlight_tone_percent * 255

        shadow_gain = 1 + shadow_amount_percent * 6
        highlight_gain = 1 + highlight_amount_percent * 6

        # extract RGB channel
        height, width = img.shape[:2]
        img = img.astype(np.float64)
        img_R, img_G, img_B = img[..., 2].reshape(-1), img[..., 1].reshape(-1), img[..., 0].reshape(-1)

        # The entire correction process is carried out in YUV space,
        # adjust highlights/shadows in Y space, and adjust colors in UV space
        # convert to Y channel (grey intensity) and UV channel (color)
        img_Y = .3 * img_R + .59 * img_G + .11 * img_B
        img_U = -img_R * .168736 - img_G * .331264 + img_B * .5
        img_V = img_R * .5 - img_G * .418688 - img_B * .081312

        # extract shadow / highlight
        shadow_map = 255 - img_Y * 255 / shadow_tone
        shadow_map[np.where(img_Y >= shadow_tone)] = 0
        highlight_map = 255 - (255 - img_Y) * 255 / (255 - highlight_tone)
        highlight_map[np.where(img_Y <= highlight_tone)] = 0

        # // Gaussian blur on tone map, for smoother transition
        if shadow_amount_percent * shadow_radius > 0:
            shadow_map = cv2.blur(shadow_map.reshape(height, width), ksize=(shadow_radius, shadow_radius)).reshape(-1)

        if highlight_amount_percent * highlight_radius > 0:
            highlight_map = cv2.blur(highlight_map.reshape(height, width), ksize=(highlight_radius, highlight_radius)).reshape(-1)

        # Tone LUT
        t = np.arange(256)
        LUT_shadow = (1 - np.power(1 - t * (1 / 255), shadow_gain)) * 255
        LUT_shadow = np.maximum(0, np.minimum(255, np.int_(LUT_shadow + .5)))
        LUT_highlight = np.power(t * (1 / 255), highlight_gain) * 255
        LUT_highlight = np.maximum(0, np.minimum(255, np.int_(LUT_highlight + .5)))

        # adjust tone
        shadow_map = shadow_map * (1 / 255)
        highlight_map = highlight_map * (1 / 255)

        iH = (1 - shadow_map) * img_Y + shadow_map * LUT_shadow[np.int_(img_Y)]
        iH = (1 - highlight_map) * iH + highlight_map * LUT_highlight[np.int_(iH)]
        img_Y = iH

        # adjust color
        # Always apply a color effect, even if color_percent is small
        # if color_percent != 0:  <- removed this condition to always apply color processing
        # Completely redesigned color adjustment for better visibility
        if color_percent > 0:
            # For positive values, create a more aggressive saturation increase
            # This approach directly scales the U and V components by a factor based on color_percent
            color_scale = 1.0 + color_percent * 3.0  # Much stronger effect: 1.0 to 4.0 scaling factor
            img_U = img_U * color_scale
            img_V = img_V * color_scale
        else:
            # For negative values, create a more aggressive saturation decrease
            color_scale = 1.0 + color_percent * 1.5  # 1.0 to 0.0 scaling factor (at -0.67)
            img_U = img_U * color_scale
            img_V = img_V * color_scale

        # re convert to RGB channel
        output_R = np.int_(img_Y + 1.402 * img_V + .5)
        output_G = np.int_(img_Y - .34414 * img_U - .71414 * img_V + .5)
        output_B = np.int_(img_Y + 1.772 * img_U + .5)

        output = np.row_stack([output_B, output_G, output_R]).T.reshape(height, width, 3)
        
        # Apply Clarity effect if enabled
        if enable_clarity and clarity_amount != 0:
            # Convert to uint8 for OpenCV processing
            output_uint8 = np.minimum(np.maximum(output, 0), 255).astype(np.uint8)
            
            # Convert to LAB color space
            lab = cv2.cvtColor(output_uint8, cv2.COLOR_RGB2LAB)
            l, a, b = cv2.split(lab)
            
            # Apply bilateral filter to L channel to create blurred version
            # This preserves edges better than Gaussian blur
            l_blur = cv2.bilateralFilter(l, -1, 10, clarity_radius)
            
            # Calculate the local contrast mask (difference between original and blurred)
            clarity_mask = l.astype(np.float32) - l_blur.astype(np.float32)
            
            # Scale the mask by the clarity amount
            clarity_mask = clarity_mask * (clarity_amount / 100.0)
            
            # Apply the mask to the L channel
            l_adjusted = np.clip(l.astype(np.float32) + clarity_mask, 0, 255).astype(np.uint8)
            
            # Merge channels back
            adjusted_lab = cv2.merge([l_adjusted, a, b])
            
            # Convert back to RGB
            output = cv2.cvtColor(adjusted_lab, cv2.COLOR_LAB2RGB)
        
        # Fix suggested by @macoocoo and @gapeot to ensure values are between 0-255 and make a copy for OpenCV compatibility
        output = np.minimum(np.maximum(output, 0), 255).astype(np.uint8).copy()
        return output 