from .websocket_audio_save import NODE_CLASS_MAPPINGS as SAVE_AUDIO_MAP
from .websocket_audio_base64 import NODE_CLASS_MAPPINGS as AUDIO_BASE64_MAP
from .websocket_audio_loader import NODE_CLASS_MAPPINGS as AUDIO_LOADER_MAP
from .websocket_audio_upload_to_url import NODE_CLASS_MAPPINGS as AUDIO_UPLOAD_URL_MAP

NODE_CLASS_MAPPINGS = {}
NODE_CLASS_MAPPINGS.update(SAVE_AUDIO_MAP)
NODE_CLASS_MAPPINGS.update(AUDIO_BASE64_MAP)
NODE_CLASS_MAPPINGS.update(AUDIO_LOADER_MAP)
NODE_CLASS_MAPPINGS.update(AUDIO_UPLOAD_URL_MAP)

NODE_DISPLAY_NAME_MAPPINGS = {
    "SaveAudioWebsocket": "Save Audio (Websocket URL)",
    "AudioToBase64Websocket": "Audio to Base64 (Output)",
    "LoadAudioBySource": "Load Audio (Base64/URL)",
    "UploadAudioOrBase64ToURL": "Upload/Base64 to URL",
}
WEB_DIRECTORY = "./web"
