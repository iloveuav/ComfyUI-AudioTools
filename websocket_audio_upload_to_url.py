import os
import time
import base64
from server import PromptServer
import folder_paths
from aiohttp import web
 
class UploadAudioOrBase64ToURL:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "source_type": (["upload", "base64"],),
                "file": ("STRING", {"default": ""}),
                "base64": ("STRING", {"default": ""}),
            }
        }
 
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("url_path", "url_full")
    FUNCTION = "save"
    CATEGORY = "api/audio"
    OUTPUT_NODE = True
 
    def _detect_base(self):
        base_env = os.environ.get("COMFYUI_BASE_URL", "").strip()
        if base_env:
            return base_env.rstrip("/")
        host = getattr(PromptServer.instance, "host", None) or getattr(PromptServer.instance, "address", None) or "127.0.0.1"
        port = getattr(PromptServer.instance, "port", None) or 8188
        return f"http://{host}:{port}"
 
    def _save_bytes(self, content_bytes, ext_hint="wav"):
        output_dir = folder_paths.get_output_directory()
        subfolder = "audio"
        full_dir = os.path.join(output_dir, subfolder)
        os.makedirs(full_dir, exist_ok=True)
        ts = str(int(time.time() * 1000))
        ext = ext_hint or "wav"
        filename = f"{ts}.{ext}"
        path = os.path.join(full_dir, filename)
        with open(path, "wb") as f:
            f.write(content_bytes)
        url_path = f"/audio?filename={filename}&subfolder={subfolder}&type=output"
        return url_path
 
    def save(self, source_type, file, base64):
        if source_type == "upload":
            file = file.strip()
            if not file:
                return ("", "")
            ext = os.path.splitext(file)[1].lower().lstrip(".") or "wav"
            input_dir = folder_paths.get_input_directory()
            file_path = os.path.join(input_dir, os.path.basename(file))
            with open(file_path, "rb") as f:
                content = f.read()
            url_path = self._save_bytes(content, ext_hint=ext)
        else:
            s = base64.strip()
            if not s:
                return ("", "")
            if s.startswith("data:audio/") and ";base64," in s:
                head, b64 = s.split(",", 1)
                try:
                    ext = head.split("/")[1].split(";")[0]
                except Exception:
                    ext = "wav"
            else:
                b64 = s
                ext = "wav"
            content = base64.b64decode(b64)
            url_path = self._save_bytes(content, ext_hint=ext)
        base = self._detect_base()
        url_full = f"{base}{url_path}"
        return (url_path, url_full)
 
    @classmethod
    def IS_CHANGED(s, source_type, file, base64):
        return time.time()
 
NODE_CLASS_MAPPINGS = {"UploadAudioOrBase64ToURL": UploadAudioOrBase64ToURL}
routes = PromptServer.instance.routes
@routes.post("/upload/audio")
async def upload_audio(request):
    post = await request.post()
    file_field = post.get("audio")
    folder_type = post.get("type", "input")
    subfolder = post.get("subfolder", "")
    overwrite = post.get("overwrite", "false")
    output_dir = folder_paths.get_directory_by_type(folder_type) or folder_paths.get_input_directory()
    if subfolder:
        output_dir = os.path.join(output_dir, subfolder)
    os.makedirs(output_dir, exist_ok=True)
    if not file_field:
        return web.json_response({"error": "no file"}, status=400)
    name = file_field.filename
    dest = os.path.join(output_dir, os.path.basename(name))
    if os.path.exists(dest) and overwrite != "true":
        ts = str(int(time.time() * 1000))
        root, ext = os.path.splitext(dest)
        dest = f"{root}_{ts}{ext}"
    with open(dest, "wb") as f:
        f.write(file_field.file.read())
    return web.json_response({"name": os.path.basename(dest), "subfolder": subfolder, "type": folder_type})
