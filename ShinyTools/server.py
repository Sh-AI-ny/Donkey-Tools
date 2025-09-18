import server
import folder_paths as comfy_paths
import os

# Get root path for ShinyTools
ROOT_PATH = os.path.join(comfy_paths.get_folder_paths("custom_nodes")[0], "ShinyTools")

# Import web object from main server
web = server.web

# Supported file extensions for viewing
SUPPORTED_VIEW_EXTENSIONS = (
    '.png',
    '.jpg',
    '.jpeg',
    '.glb',
    '.gltf',
    '.obj',
    '.fbx',
    '.stl',
    '.usdz'
)

# Get the web server configuration to check for local clients
web_conf = None

def set_web_conf(new_web_conf):
    global web_conf
    web_conf = new_web_conf

# Create CORS middleware for cross-origin resource sharing
def create_cors_middleware():
    @web.middleware
    async def cors_middleware(request: web.Request, handler):
        if request.method == "OPTIONS":
            # Pre-flight request
            response = web.Response()
        else:
            response = await handler(request)

        # Add CORS headers
        response.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        return response

    return cors_middleware

# Add route for viewing files
@server.PromptServer.instance.routes.get("/viewfile")
async def view_file(request):
    query = request.rel_url.query
    
    # Security check - no web_conf means we don't restrict to local IPs only
    if (web_conf is None or request.remote in web_conf['clients_ip']) and "filepath" in query:
        filepath = query["filepath"]
        
        print(f"[ShinyTools] Serving file: {filepath}")
        
        if filepath.lower().endswith(SUPPORTED_VIEW_EXTENSIONS) and os.path.exists(filepath):
            return web.FileResponse(filepath)
    
    return web.Response(status=404) 