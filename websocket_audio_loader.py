import time
import io
import os
import urllib.request
import base64
import numpy as np
import soundfile as sf
import torch
 
class LoadAudioBySource:
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "source_type": (["base64", "url"],),
                "base64": ("STRING", {"default": ""}),
                "url": ("STRING", {"default": ""}),
            }
        }
 
    RETURN_TYPES = ("AUDIO",)
    RETURN_NAMES = ("audio",)
    FUNCTION = "load_audio"
    CATEGORY = "api/audio"
 
    def _read_audio_bytes(self, data):
        try:
            with sf.SoundFile(io.BytesIO(data)) as f:
                samples = f.read(dtype="float32", always_2d=True)
                sr = int(f.samplerate)
        except Exception:
            raise
        arr = np.asarray(samples, dtype=np.float32)
        ch = arr.shape[1]
        frames = arr.shape[0]
        arr = arr.reshape(frames, ch)
        arr = arr.T
        t = torch.from_numpy(arr).unsqueeze(0)
        return {"waveform": t, "sample_rate": sr}
 
    def load_audio(self, source_type, base64, url):
        if source_type == "base64":
            s = base64.strip()
            if not s:
                raise Exception("base64 不能为空")
            if s.startswith("data:audio/") and ";base64," in s:
                _, b64 = s.split(",", 1)
            else:
                b64 = s
            data = io.BytesIO()
            data.write(base64.b64decode(b64))
            return (self._read_audio_bytes(data.getvalue()),)
        else:
            u = url.strip()
            if not u:
                raise Exception("url 不能为空")
            req = urllib.request.Request(u, headers={"ngrok-skip-browser-warning": "1", "User-Agent": "ComfyUI-AudioLoader"})
            with urllib.request.urlopen(req) as resp:
                content = resp.read()
            return (self._read_audio_bytes(content),)
 
    @classmethod
    def IS_CHANGED(s, source_type, base64, url):
        return time.time()
 
NODE_CLASS_MAPPINGS = {"LoadAudioBySource": LoadAudioBySource}
