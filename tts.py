"""Text-to-speech platform for SiliconFlow (CosyVoice2)."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from homeassistant.components.tts import TextToSpeechEntity, TtsAudioType, Voice
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import SiliconFlowError, async_synthesize
from .const import (
    CONF_API_KEY,
    CONF_MODEL,
    CONF_SPEED,
    CONF_VOICE,
    DEFAULT_MODEL,
    DEFAULT_SPEED,
    DEFAULT_VOICE,
    DOMAIN,
    PRESET_VOICES,
    SUPPORTED_LANGUAGES,
    DEFAULT_LANGUAGE,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the SiliconFlow TTS entity."""
    async_add_entities([SiliconFlowTTSEntity(config_entry)])


class SiliconFlowTTSEntity(TextToSpeechEntity):
    """SiliconFlow CosyVoice2 speech synthesis."""

    _attr_has_entity_name = False
    _attr_supported_languages = SUPPORTED_LANGUAGES
    _attr_default_language = DEFAULT_LANGUAGE
    _attr_should_poll = False
    _attr_supported_options = ["voice", "speed"]

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialize the entity from the config entry (options win over data)."""
        self._entry = entry
        self._config: dict[str, Any] = {**entry.data, **entry.options}
        self._api_key = str(
            entry.data.get(CONF_API_KEY) or entry.options.get(CONF_API_KEY) or ""
        )
        self._config.pop(CONF_API_KEY, None)
        self._model: str = self._config.get(CONF_MODEL, DEFAULT_MODEL)
        self._voice: str = self._config.get(CONF_VOICE, DEFAULT_VOICE)
        self._speed: float = float(self._config.get(CONF_SPEED, DEFAULT_SPEED))

        label = PRESET_VOICES.get(self._voice, self._voice)
        short = label.split(" · ")[0]
        # has_entity_name stays False so the entity id is tts.cosyvoice_diana
        # instead of the device name repeated twice.
        self._attr_name = f"CosyVoice {short}"
        self._attr_unique_id = f"{entry.entry_id}-tts"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="SiliconFlow TTS",
            manufacturer="SiliconFlow",
            model=self._model,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://cloud.siliconflow.cn/",
        )

    def async_get_supported_voices(self, language: str) -> list[Voice] | None:
        """Return the preset voices (a cloned voice id can still be set manually)."""
        return [
            Voice(voice_id=voice_id, name=label)
            for voice_id, label in PRESET_VOICES.items()
        ]

    async def async_get_tts_audio(
        self, message: str, language: str, options: dict[str, Any]
    ) -> TtsAudioType:
        """Synthesize and return (extension, bytes)."""
        voice = str(options.get("voice") or self._voice)
        try:
            speed = float(options.get("speed") or self._speed)
        except (TypeError, ValueError):
            speed = self._speed

        if not self._api_key:
            raise HomeAssistantError("SiliconFlow TTS 未配置 API Key")
        try:
            audio = await async_synthesize(
                self.hass,
                self._api_key,
                self._model,
                voice,
                speed,
                message,
            )
        except SiliconFlowError as err:
            _LOGGER.error("SiliconFlow TTS failed: %s", err.reason)
            raise HomeAssistantError(f"SiliconFlow TTS 合成失败：{err.reason}") from err

        return "mp3", audio

    @property
    def extra_state_attributes(self) -> Mapping[str, Any]:
        """Expose the active configuration for debugging."""
        return {
            "model": self._model,
            "voice": self._voice,
            "speed": self._speed,
        }
