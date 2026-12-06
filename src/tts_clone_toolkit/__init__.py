"""TTS Clone Toolkit: reusable text-only zero-shot voice cloning.

Public API::

    from tts_clone_toolkit import TTSClone, TTSConfig

"""

from .config import Config, ConfigError, TTSConfig
from .engine import CosyVoice3Engine, TTSError, split_text
from .service import SynthesisResult, TTSBackend, TTSClone, synthesize_to_file

__version__ = "0.1.0"

__all__ = [
    "Config",
    "ConfigError",
    "CosyVoice3Engine",
    "SynthesisResult",
    "TTSBackend",
    "TTSClone",
    "TTSConfig",
    "TTSError",
    "split_text",
    "synthesize_to_file",
]
