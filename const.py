"""Constants for the SiliconFlow text-to-speech integration."""

DOMAIN = "siliconflow_tts"

CONF_API_KEY = "api_key"
CONF_MODEL = "model"
CONF_VOICE = "voice"
CONF_SPEED = "speed"

API_URL = "https://api.siliconflow.cn/v1/audio/speech"
REQUEST_TIMEOUT = 60
MAX_AUDIO_BYTES = 25 * 1024 * 1024

DEFAULT_MODEL = "FunAudioLLM/CosyVoice2-0.5B"
DEFAULT_VOICE = "diana"
DEFAULT_SPEED = 1.0
MIN_SPEED = 0.5
MAX_SPEED = 2.0

# System preset voices of FunAudioLLM/CosyVoice2-0.5B on SiliconFlow.
# A cloned (dynamic) voice id can be pasted instead — the selector allows it.
PRESET_VOICES = {
    "alex": "Alex · 沉稳男声",
    "anna": "Anna · 温柔女声",
    "bella": "Bella · 明亮女声",
    "benjamin": "Benjamin · 低沉男声",
    "charles": "Charles · 磁性男声",
    "claire": "Claire · 清亮女声",
    "david": "David · 青年男声",
    "diana": "Diana · 活泼女声",
}

SUPPORTED_LANGUAGES = ["zh-CN", "en-US"]
DEFAULT_LANGUAGE = "zh-CN"

# The API expects "<model>:<voice>" for system voices; a cloned voice id is
# already fully qualified and must be passed through unchanged.
VOICE_SEPARATOR = ":"
