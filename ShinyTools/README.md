# ShinyTools - A Comprehensive Utility Suite for ComfyUI

**ShinyTools** is a powerful collection of custom nodes designed to extend the functionality of ComfyUI, improve workflow automation with n8n, and provide advanced control over your generation pipeline.

This document provides an overview of all the nodes included in this pack.

---

## Node Catalog

The suite is organized into several categories for ease of use.

### File & Data Handling

These nodes are for advanced loading, saving, and manipulation of files and data.

| Node Name | Category | Description | Functionality & Usage Example |
|---|---|---|---|
| **Shiny Full Loader** | `ShinyTools/Loaders` | A master loader that can handle checkpoints, LoRAs, ControlNets, and VAEs all from one node. | **Does:** Simplifies complex setups by combining multiple loaders into one. It dynamically provides the correct output based on the model type selected. <br/> **Example:** `Shiny Full Loader (Checkpoint) -> KSampler`. `Shiny Full Loader (LoRA) -> Checkpoint -> KSampler`. |
| **Shiny Smart Image Loader** | `ShinyTools/Loaders` | An intelligent image loader that can load a single image, a sequence of images from a folder, or a random image from a folder. | **Does:** Provides flexible image loading options for batch processing or varied inputs without changing the workflow. <br/> **Example:** Point to a folder of images and use the `batch` mode to process them sequentially. |
| **Shiny Lora Loader** | `ShinyTools/Loaders` | A dedicated LoRA loader with a simple dropdown menu to select from available LoRA models. | **Does:** Offers a more user-friendly way to select LoRAs compared to text-based inputs. <br/> **Example:** `Checkpoint -> Shiny Lora Loader -> KSampler`. |
| **Shiny Text Loader** | `ShinyTools/Loaders` | Loads text content from a `.txt` file. | **Does:** Allows you to use external text files as inputs for prompts, seeds, or other parameters. <br/> **Example:** `Shiny Text Loader -> Prompt Input`. |
| **Shiny Image Web Loader** | `ShinyTools/Loaders` | Downloads and loads an image directly from a URL. | **Does:** Fetches an image from the web to be used in your workflow, avoiding the need to download it manually. <br/> **Example:** `(URL String) -> Shiny Image Web Loader -> Image Input`. |
| **Shiny Simple Saver** | `ShinyTools/Savers` | A basic but powerful image saver with built-in filename formatting. | **Does:** Saves output images with customizable, dynamic filenames using timestamps, seeds, or prompt words. <br/> **Example:** `VAE Decode -> Shiny Simple Saver`. |
| **Shiny Multi-Saver** | `ShinyTools/Savers` | An advanced saver that can save multiple data types (images, text, JSON) simultaneously. | **Does:** Centralizes the saving process for complex workflows that produce multiple outputs. <br/> **Example:** Connect an image, a prompt string, and a JSON object to save them all with a consistent base filename. |
| **Shiny Text Saver** | `ShinyTools/Savers` | Saves string data to a `.txt` file. | **Does:** Useful for logging prompts, seeds, or metadata alongside your generated images. <br/> **Example:** `(Prompt String) -> Shiny Text Saver`. |

### n8n & API Integration

Nodes built to connect ComfyUI with the n8n automation platform.

| Node Name | Category | Description | Functionality & Usage Example |
|---|---|---|---|
| **Shiny n8n Converter** | `ShinyTools/n8n` | Converts various ComfyUI outputs (text, numbers, images, masks, latents) into a single, structured JSON object for n8n. | **Does:** Encodes images to base64 and packages all inputs into a clean JSON string, perfect for sending to n8n via a webhook. <br/> **Example:** `(Image, Prompt, Seed) -> Shiny n8n Converter -> n8n Bridge Node`. |
| **n8n JSON Parser Helper** | `ShinyTools/n8n` | Parses an incoming JSON string (from n8n) and extracts specific data fields (text, numbers, etc.). | **Does:** The reverse of the converter. It allows you to control a ComfyUI workflow using data sent from n8n. <br/> **Example:** `(n8n Webhook JSON) -> n8n JSON Parser Helper -> (Text for Prompt, Number for Seed)`. |
| **n8n Image Helper** | `ShinyTools/n8n` | Decodes a base64 string from a JSON input back into an image. | **Does:** A specialized tool to extract images sent from n8n or another API. <br/> **Example:** `(n8n Webhook JSON) -> n8n Image Helper -> VAE Encode`. |

### Image & Latent Manipulation

Nodes for advanced image processing and creative effects.

| Node Name | Category | Description | Functionality & Usage Example |
|---|---|---|---|
| **Shiny RAW** | `ShinyTools/Image` | Applies camera RAW-style adjustments like exposure, contrast, temperature, and tint to an image. | **Does:** Provides powerful, fine-grained color and tone correction for final images. <br/> **Example:** `VAE Decode -> Shiny RAW -> Save Image`. |
| **Shiny Shadow/Highlight** | `ShinyTools/Image` | Independently adjusts the brightness of the shadow and highlight areas of an image. | **Does:** A professional-grade tool for recovering detail from dark shadows or bright highlights without affecting the rest of the image. <br/> **Example:** `VAE Decode -> Shiny Shadow/Highlight -> Save Image`. |
| **Shiny Surface Blur** | `ShinyTools/Image` | A smart blur that smooths surfaces while preserving edge detail. | **Does:** Excellent for skin smoothing, noise reduction, or creating a soft, stylized look without making the image look blurry. <br/> **Example:** `VAE Decode -> Shiny Surface Blur -> Save Image`. |
| **Latent Blending** | `ShinyTools/Latent` | Blends two latent spaces together using a mask. | **Does:** Allows for creative combinations of different generated concepts within a single image. <br/> **Example:** `(Latent A, Latent B, Mask) -> Latent Blending -> VAE Decode`. |
| **Shiny Previewer** | `ShinyTools/Misc` | A simple, compact image previewer. | **Does:** Provides a smaller alternative to the default preview node for keeping workflows clean. <br/> **Example:** `VAE Decode -> Shiny Previewer`. |

### Text & List Manipulation

A suite of tools for procedural text and list generation, perfect for creating dynamic prompts.

| Node Name | Category | Description | Functionality & Usage Example |
|---|---|---|---|
| **Shiny Common Words** | `ShinyTools/Text` | Takes a string and removes common "stop words" (like 'a', 'the', 'is'), outputting only the important keywords. | **Does:** Helps distill a sentence down to its core concepts, useful for prompt engineering. <br/> **Example:** `"A beautiful painting of a horse" -> Shiny Common Words -> "beautiful painting horse"`. |
| **Shiny String to List** | `ShinyTools/Text` | Converts a string into a list, splitting by a specified delimiter (e.g., comma, newline). | **Does:** The first step in creating dynamic prompts. Takes a list of words and prepares them for further processing. <br/> **Example:** `"cat, dog, bird" -> Shiny String to List -> (List Output)`. |
| **Shiny List to String** | `ShinyTools/Text` | Converts a list back into a single string, with options for selecting items randomly or sequentially. | **Does:** The final step in dynamic prompt creation. Can pick one random word from a list or cycle through them for batch runs. <br/> **Example:** `(List Input) -> Shiny List to String -> (Prompt String)`. |
| **Shiny List Replace** | `ShinyTools/Text` | Finds and replaces items in a list with items from another list. | **Does:** Allows for complex, rule-based text generation. For example, replace a generic term like `[animal]` with a specific one from another list. <br/> **Example:** `(List A: "a photo of an [animal]")`, `(List B: "cat", "dog")` -> `Shiny List Replace` -> `"a photo of a cat"`. |
| **Shiny List to Files** | `ShinyTools/Text` | Saves each item in a list as a separate text file. | **Does:** Useful for creating datasets or saving generated prompts/metadata to individual files. <br/> **Example:** `(List of Prompts) -> Shiny List to Files`. |
| **Shiny Linux Path Converter** | `ShinyTools/Utils` | Converts Windows-style paths (`\`) to Unix/Linux-style paths (`/`). | **Does:** A utility to ensure path compatibility when moving workflows between Windows and Linux-based systems (like Docker). |

---

## Installation

1.  Place or clone the `ShinyTools` folder into your ComfyUI's `custom_nodes` directory.
2.  **Restart the ComfyUI service** for the nodes to be loaded.
3.  The nodes will appear in the "Add Node" menu, organized into the categories listed above (e.g., `ShinyTools/Loaders`, `ShinyTools/n8n`). 