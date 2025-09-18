import requests
import traceback

class ShinySlackPublicExposer:
    """
    Shiny Slack Public Exposur - Makes a Slack file public using its file ID.
    Provide a Slack Bot Token with `files:write` and `files:read` permissions.
    """

    CATEGORY = "ShinyTools/API"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("public_url",)
    FUNCTION = "make_public"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "bot_token": ("STRING", {"multiline": False, "placeholder": "xoxb-..."}),
                "file_id": ("STRING", {"multiline": False, "placeholder": "F..."}),
            }
        }

    def make_public(self, bot_token, file_id):
        if not bot_token or not file_id:
            return ("Error: bot_token and file_id must be provided.",)
        
        try:
            # Step 1: Attempt to make the file public
            print(f"[ShinySlackPublicExposer] Attempting to share file publicly: {file_id}")
            share_url = "https://slack.com/api/files.sharedPublicURL"
            headers = {
                "Authorization": f"Bearer {bot_token}",
                "Content-Type": "application/x-www-form-urlencoded"
            }
            data = { "file": file_id }
            response = requests.post(share_url, headers=headers, data=data)
            response.raise_for_status()
            result = response.json()

            if not result.get("ok"):
                error_message = f"Slack API Error (files.sharedPublicURL): {result.get('error', 'Unknown error')}"
                print(f"[ShinySlackPublicExposer] {error_message}")
                return (error_message,)

            # Step 2: Check for permalink in the response
            permalink = result.get("file", {}).get("permalink_public")
            if permalink:
                print(f"[ShinySlackPublicExposer] Successfully generated public URL: {permalink}")
                return (permalink,)

            # Step 3: If not found, file might already be public. Query file info.
            print(f"[ShinySlackPublicExposer] Permalink not in share response, checking file info for: {file_id}")
            info_url = "https://slack.com/api/files.info"
            info_params = {"file": file_id}
            info_headers = {"Authorization": f"Bearer {bot_token}"}
            info_response = requests.get(info_url, headers=info_headers, params=info_params)
            info_response.raise_for_status()
            info_result = info_response.json()

            if not info_result.get("ok"):
                error_message = f"Slack API Error (files.info): {info_result.get('error', 'Unknown error')}"
                print(f"[ShinySlackPublicExposer] {error_message}")
                return (error_message,)
            
            permalink = info_result.get("file", {}).get("permalink_public")
            if permalink:
                print(f"[ShinySlackPublicExposer] Found existing public URL: {permalink}")
                return (permalink,)
            
            # Step 4: If still no permalink, something is wrong.
            error_message = "Could not retrieve public permalink. Check file ID and token permissions (files:write and files:read)."
            print(f"[ShinySlackPublicExposer] {error_message}")
            return (error_message,)

        except requests.exceptions.HTTPError as e:
            error_message = f"HTTP Error: {e.response.status_code} - {e.response.text}"
            print(f"[ShinySlackPublicExposer] {error_message}")
            print(traceback.format_exc())
            return (error_message,)
        except requests.exceptions.RequestException as e:
            error_message = f"Request failed: {e}"
            print(f"[ShinySlackPublicExposer] {error_message}")
            print(traceback.format_exc())
            return (error_message,)
        except Exception as e:
            error_message = f"An unexpected error occurred: {e}"
            print(f"[ShinySlackPublicExposer] {error_message}")
            print(traceback.format_exc())
            return (error_message,)

# Registration for ComfyUI
NODE_CLASS_MAPPINGS = {
    "ShinySlackPublicExposer": ShinySlackPublicExposer,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ShinySlackPublicExposer": "Shiny Slack Public Exposur",
} 