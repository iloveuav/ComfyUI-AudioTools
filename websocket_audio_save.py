import os
import time
import numpy as np
import io
import wave
import base64
from aiohttp import web
from server import PromptServer
import folder_paths

class SaveAudioWebsocket:
    @classmethod
    def INPUT_TYPES(s):
        return {"required": {"audio": ("AUDIO",)}}

    RETURN_TYPES = ("STRING", "STRING", "STRING")
    RETURN_NAMES = ("url_path", "url_full", "base64")
    FUNCTION = "save_audio"
    CATEGORY = "api/audio"
    OUTPUT_NODE = True

    def save_audio(self, audio):
        output_dir = folder_paths.get_output_directory()
        subfolder = "audio"
        full_dir = os.path.join(output_dir, subfolder)
        os.makedirs(full_dir, exist_ok=True)
        sample_rate = audio.get("sample_rate", 44100)
        waveform = audio.get("waveform", None)
        ts = str(int(time.time() * 1000))
        filename = f"{ts}.wav"
        path = os.path.join(full_dir, filename)
        if waveform is not None:
            x = waveform[0].detach().cpu().numpy()
            if x.ndim == 1:
                data = x.astype(np.float32)
                ch = 1
            else:
                data = x.T.astype(np.float32)
                ch = data.shape[1]
            data = np.clip(data, -1.0, 1.0)
            frames = (data * 32767.0).clip(-32768, 32767).astype(np.int16).tobytes()
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(ch)
                wf.setsampwidth(2)
                wf.setframerate(int(sample_rate))
                wf.writeframes(frames)
            with open(path, "wb") as f:
                f.write(buf.getvalue())
        url_path = f"/audio?filename={filename}&subfolder={subfolder}&type=output"
        base_env = os.environ.get("COMFYUI_BASE_URL", "").strip()
        if base_env:
            base = base_env.rstrip("/")
        else:
            host = getattr(PromptServer.instance, "host", None) or getattr(PromptServer.instance, "address", None) or "127.0.0.1"
            port = getattr(PromptServer.instance, "port", None) or 8188
            scheme = "http"
            base = f"{scheme}://{host}:{port}"
        url_full = f"{base}{url_path}"
        b64 = ""
        try:
            with open(path, "rb") as f:
                b64 = "data:audio/wav;base64," + base64.b64encode(f.read()).decode("ascii")
        except Exception:
            b64 = ""
        return (url_path, url_full, b64)

    @classmethod
    def IS_CHANGED(s, audio):
        return time.time()

NODE_CLASS_MAPPINGS = {"SaveAudioWebsocket": SaveAudioWebsocket}

routes = PromptServer.instance.routes

@routes.get("/audio")
async def view_audio(request):
    query = request.rel_url.query
    filename = query.get("filename", "")
    subfolder = query.get("subfolder", "")
    dir_type = query.get("type", "output")
    base_dir = folder_paths.get_directory_by_type(dir_type) or folder_paths.get_output_directory()
    full_dir = os.path.join(base_dir, subfolder) if subfolder else base_dir
    full_path = os.path.abspath(os.path.join(full_dir, filename))
    try:
        common = os.path.commonpath((base_dir, full_path))
    except Exception:
        common = ""
    if not full_path.startswith(common):
        return web.Response(status=403)
    if not os.path.isfile(full_path):
        return web.Response(status=404)
    ext = os.path.splitext(full_path)[1].lower()
    ctype = "application/octet-stream"
    if ext == ".wav":
        ctype = "audio/wav"
    elif ext == ".mp3":
        ctype = "audio/mpeg"
    elif ext == ".flac":
        ctype = "audio/flac"
    elif ext == ".ogg":
        ctype = "audio/ogg"
    elif ext == ".m4a":
        ctype = "audio/mp4"
    elif ext == ".aac":
        ctype = "audio/aac"
    elif ext == ".webm":
        ctype = "audio/webm"
    elif ext == ".opus":
        ctype = "audio/ogg"
    with open(full_path, "rb") as f:
        data = f.read()
    return web.Response(body=data, content_type=ctype, headers={"Content-Disposition": f'filename="{filename}"'})
