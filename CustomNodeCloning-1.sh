#!/bin/bash

# Navigate to ComfyUI custom_nodes directory
cd custom_nodes

# Simple installations (no dependencies)
git clone https://github.com/chibiace/ComfyUI-Chibi-Nodes
git clone https://github.com/Comfy-Org/ComfyUI-Manager
git clone https://github.com/Suzie1/ComfyUI_Comfyroll_CustomNodes
git clone https://github.com/cubiq/ComfyUI_essentials
git clone https://github.com/chrisgoringe/cg-image-filter
git clone https://github.com/chrisgoringe/cg-use-everywhere
git clone https://github.com/pythongosssss/ComfyUI-Custom-Scripts
git clone https://github.com/edelvarden/comfyui_image_metadata_extension
git clone https://github.com/PGCRT/CRT-Nodes
git clone https://github.com/rgthree/rgthree-comfy

# Standard installations (with requirements.txt)
for repo in \
    "crystian/ComfyUI-Crystools" \
    "city96/ComfyUI-GGUF" \
    "kijai/ComfyUI-KJNodes" \
    "kijai/ComfyUI-WanVideoWrapper" \
    "mit-han-lab/ComfyUI-nunchaku" \
    "kijai/ComfyUI-DepthAnythingV2" \
    "Jonseed/ComfyUI-Detail-Daemon" \
    "farizrifqi/ComfyUI-Image-Saver" \
    "ltdrdata/ComfyUI-Impact-Subpack" \
    "1038lab/ComfyUI-RMBG" \
    "Kosinkadink/ComfyUI-VideoHelperSuite" \
    "WASasquatch/was-node-suite-comfyui"
do
    dir_name=$(basename $repo)
    git clone https://github.com/${repo}
    if [ -f "${dir_name}/requirements.txt" ]; then
        pip install -r "${dir_name}/requirements.txt"
    fi
done

# DaxNodes (needs FFmpeg)
git clone https://github.com/Daxamur/DaxNodes
pip install -r DaxNodes/requirements.txt

# Complex installations
git clone https://github.com/kijai/ComfyUI-Hunyuan3DWrapper
pip install -r ComfyUI-Hunyuan3DWrapper/requirements.txt

git clone https://github.com/yolain/ComfyUI-Easy-Use
pip install -r ComfyUI-Easy-Use/requirements.txt

git clone https://github.com/Fannovel16/ComfyUI-Frame-Interpolation
cd ComfyUI-Frame-Interpolation && python install.py && cd ..

git clone https://github.com/ltdrdata/ComfyUI-Impact-Pack
pip install -r ComfyUI-Impact-Pack/requirements.txt
cd ComfyUI-Impact-Pack && python install.py && cd ..

git clone https://github.com/chflame163/ComfyUI_LayerStyle
pip install -r ComfyUI_LayerStyle/requirements.txt

# Special recursive clone
git clone --recursive https://github.com/ssitu/ComfyUI_UltimateSDUpscale

# IG2MV requires other nodes first
git clone https://github.com/hunzmusic/ComfyUI-IG2MV

echo "Installation complete! Note: ShinyTools was not found."
echo "Remember to install FFmpeg for DaxNodes: sudo apt install ffmpeg"
echo "ComfyUI-IG2MV requires ComfyUI-MVAdapter and ComfyUI-Hunyuan3DWrapper to be installed first."