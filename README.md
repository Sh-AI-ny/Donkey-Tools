# Donkey Tools - Salad ComfyUI Setup Automation

Automated scripts and custom nodes for rapid ComfyUI deployment on Salad Cloud. Designed to minimize setup time and preserve precious Salad credits through efficient, reliable automation.

## 🎯 Purpose

This repository provides:
- **Automated custom node installation** - One script installs 25+ essential custom nodes
- **ShinyTools custom node suite** - Advanced utility nodes for workflow automation and n8n integration
- **Salad-optimized setup** - Fast deployment to minimize credit consumption
- **Dependency management** - Handles complex installation requirements automatically

## 🚀 Quick Start

### Prerequisites
- Salad Cloud instance with ComfyUI
- SSH/terminal access to your Salad container
- Basic familiarity with bash scripts

### Installation

1. **Clone this repository in your Salad instance:**
```bash
git clone https://github.com/your-username/Donkey-Tools.git
cd Donkey-Tools
```

2. **Make the script executable:**
```bash
chmod +x CustomNodeCloning-1.sh
```

3. **Navigate to ComfyUI and run the setup:**
```bash
cd /path/to/ComfyUI
../Donkey-Tools/CustomNodeCloning-1.sh
```

4. **Install ShinyTools manually:**
```bash
cp -r ../Donkey-Tools/ShinyTools custom_nodes/
pip install -r custom_nodes/ShinyTools/requirements.txt
```

5. **Restart ComfyUI** to load all new nodes

## 📦 What Gets Installed

### Core Custom Nodes (via CustomNodeCloning-1.sh)
The script automatically installs these essential custom nodes:

**Simple Installations:**
- ComfyUI-Chibi-Nodes - Additional utility nodes
- ComfyUI-Manager - Essential node management
- ComfyUI_Comfyroll_CustomNodes - Comprehensive node collection
- ComfyUI_essentials - Core utility nodes
- cg-image-filter & cg-use-everywhere - Image processing tools
- ComfyUI-Custom-Scripts - Workflow enhancements
- comfyui_image_metadata_extension - Metadata handling
- CRT-Nodes - Creative effects
- rgthree-comfy - Advanced workflow tools

**Advanced Installations (with dependencies):**
- ComfyUI-Crystools - Crystal-themed tools
- ComfyUI-GGUF - GGUF model support
- ComfyUI-KJNodes - Kijai's essential nodes
- ComfyUI-WanVideoWrapper - Video processing
- ComfyUI-nunchaku - Performance optimization
- ComfyUI-DepthAnythingV2 - Depth estimation
- ComfyUI-Detail-Daemon - Detail enhancement
- ComfyUI-Image-Saver - Advanced saving options
- ComfyUI-Impact-Subpack - Impact pack utilities
- ComfyUI-RMBG - Background removal
- ComfyUI-VideoHelperSuite - Video tools
- was-node-suite-comfyui - WAS utilities

**Complex Installations:**
- DaxNodes (requires FFmpeg)
- ComfyUI-Hunyuan3DWrapper - 3D model support
- ComfyUI-Easy-Use - Simplified interfaces
- ComfyUI-Frame-Interpolation - Video interpolation
- ComfyUI-Impact-Pack - Advanced impact tools
- ComfyUI_LayerStyle - Layer effects
- ComfyUI_UltimateSDUpscale - Upscaling tools
- ComfyUI-IG2MV - Image-to-multiview generation

### ShinyTools Custom Node Suite
A comprehensive utility package including:

**File & Data Handling:**
- **Shiny Full Loader** - Universal model loader (checkpoints, LoRAs, ControlNets, VAEs)
- **Shiny Smart Image Loader** - Intelligent image loading with batch support
- **Shiny Lora Loader** - User-friendly LoRA selection
- **Shiny Text Loader** - External text file integration
- **Shiny Image Web Loader** - Direct URL image loading
- **Shiny Simple/Multi Saver** - Advanced saving with dynamic filenames

**n8n & API Integration:**
- **Shiny n8n Converter** - Convert ComfyUI outputs to JSON for n8n
- **n8n JSON Parser Helper** - Parse incoming n8n data
- **n8n Image Helper** - Handle base64 image data from APIs

**Image & Latent Processing:**
- **Shiny RAW** - Camera RAW-style adjustments
- **Shiny Shadow/Highlight** - Professional shadow/highlight control
- **Shiny Surface Blur** - Smart blur preserving edges
- **Latent Blending** - Advanced latent space mixing
- **Shiny Previewer** - Compact image preview

**Text & List Manipulation:**
- **Shiny Common Words** - Remove stop words from text
- **Shiny String to List** - Convert strings to lists for dynamic prompts
- **Shiny List to String** - Convert lists back with random/sequential selection
- **Shiny List Replace** - Advanced find/replace in lists
- **Shiny List to Files** - Save list items as separate files
- **Shiny Linux Path Converter** - Windows to Linux path conversion

## ⚡ Salad-Specific Optimizations

### Credit Conservation Strategies
- **Fast parallel installation** - Multiple repos clone simultaneously
- **Dependency batching** - Groups pip installs to reduce overhead
- **Error handling** - Continues on individual failures to maximize success
- **Progress indicators** - Clear feedback on installation status

### Performance Features
- **Minimal restart requirements** - Most nodes load without ComfyUI restart
- **Efficient file organization** - Proper directory structure for fast loading
- **Memory optimization** - ShinyTools designed for cloud environments

## 🔧 Advanced Usage

### Custom Installation
Run only specific parts of the setup:

```bash
# Install only simple nodes (no dependencies)
sed -n '6,16p' CustomNodeCloning-1.sh | bash

# Install only nodes with requirements.txt
sed -n '18,38p' CustomNodeCloning-1.sh | bash

# Install only complex nodes
sed -n '44,66p' CustomNodeCloning-1.sh | bash
```

### Environment Variables
Customize installation behavior:
```bash
export COMFYUI_PATH="/app/ComfyUI"    # Custom ComfyUI path
export SKIP_DEPS="true"               # Skip pip installs
export PARALLEL_CLONE="true"          # Enable parallel git clones
```

### ShinyTools Configuration
After installation, ShinyTools nodes appear in these categories:
- `ShinyTools/Loaders` - File and model loading
- `ShinyTools/Savers` - Output saving utilities  
- `ShinyTools/n8n` - API integration tools
- `ShinyTools/Image` - Image processing
- `ShinyTools/Latent` - Latent space operations
- `ShinyTools/Text` - Text manipulation
- `ShinyTools/Utils` - Utility functions
- `ShinyTools/Misc` - Miscellaneous tools

## 🚨 Important Notes

### Dependencies
- **FFmpeg required** for DaxNodes: `sudo apt install ffmpeg`
- **ComfyUI-MVAdapter** needed before ComfyUI-IG2MV (install manually if needed)
- **Python 3.8+** required for all nodes

### Installation Order
The script handles dependencies automatically, but some nodes have specific requirements:
1. ComfyUI-Hunyuan3DWrapper must be installed before ComfyUI-IG2MV
2. ComfyUI-Impact-Pack requires ComfyUI-Impact-Subpack
3. Some nodes may need ComfyUI restart to function properly

### Troubleshooting
- **Permission errors**: Run `chmod +x CustomNodeCloning-1.sh`
- **Git clone failures**: Check internet connectivity and repository availability
- **Missing dependencies**: Manually install with `pip install -r requirements.txt`
- **Node not appearing**: Restart ComfyUI completely

## 📋 Post-Installation Checklist

After running the installation:

1. ✅ **Restart ComfyUI** - Essential for loading new nodes
2. ✅ **Install FFmpeg** - Required for video processing nodes
3. ✅ **Test ShinyTools** - Try a simple Shiny Full Loader workflow
4. ✅ **Check ComfyUI-Manager** - Verify all nodes loaded successfully
5. ✅ **Update models** - Download any required checkpoints/LoRAs
6. ✅ **Test workflow** - Run a simple generation to verify everything works

## 🤝 Contributing

To add new nodes to the installation script:
1. Add simple clones to the first section
2. Add nodes with requirements.txt to the loop section
3. Add complex installations with custom logic to the end
4. Update this README with the new node descriptions

## ⚠️ Disclaimer

This automation is designed for Salad Cloud environments. Some nodes may require additional system dependencies or specific GPU configurations. Always test in a development environment before deploying to production workflows.

---

**Save time, save credits, create amazing content!** 🚀
