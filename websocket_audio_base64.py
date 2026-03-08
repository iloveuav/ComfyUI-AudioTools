import time
import io
import base64
import numpy as np
import folder_paths
import wave
 
class AudioToBase64Websocket:
    @classmethod
    def INPUT_TYPES(s):
        return {"required": {"audio": ("AUDIO",)}}
 
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("base64",)
    FUNCTION = "to_base64"
    CATEGORY = "api/audio"
    OUTPUT_NODE = True
 
    def to_base64(self, audio):
        sr = audio.get("sample_rate", 44100)
        x = audio.get("waveform", None)
        if x is None:
            return ("",)
        w = x[0].detach().cpu().numpy()
        if w.ndim == 1:
            data = w.astype(np.float32)
            ch = 1
            frames = (data * 32767.0).clip(-32768, 32767).astype(np.int16).tobytes()
        else:
            data = w.T.astype(np.float32)
            ch = data.shape[1]
            frames = (data * 32767.0).clip(-32768, 32767).astype(np.int16).tobytes()
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(ch)
            wf.setsampwidth(2)
            wf.setframerate(int(sr))
            wf.writeframes(frames)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        s = f"data:audio/wav;base64,{b64}"
        return (s,)
 
    @classmethod
    def IS_CHANGED(s, audio):
        return time.time()
 
NODE_CLASS_MAPPINGS = {"AudioToBase64Websocket": AudioToBase64Websocket}
