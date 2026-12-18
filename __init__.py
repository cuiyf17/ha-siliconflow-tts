"""SiliconFlow TTS integration setup."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import (
    CONF_API_KEY,
    CONF_VOICE,
    DEFAULT_VOICE,
    DOMAIN,
    PRESET_VOICES,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.TTS]


def _desired_title(entry: ConfigEntry) -> str:
    """Return the voice-labelled entry title for the current configuration."""
    cfg = {**entry.data, **entry.options}
    voice = str(cfg.get(CONF_VOICE) or DEFAULT_VOICE)
    label = PRESET_VOICES.get(voice, voice)
    return f"SiliconFlow {label.split(' · ')[0]}"


async def async_migrate_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Move the API key to data only and bump the entry version."""
    if config_entry.version > 2:
        _LOGGER.error(
            "Unsupported SiliconFlow TTS config version %s", config_entry.version
        )
        return False
    if config_entry.version < 2:
        data = dict(config_entry.data)
        options = dict(config_entry.options)
        # Options used to win when both copies existed, so prefer that copy.
        api_key = options.get(CONF_API_KEY) or data.get(CONF_API_KEY)
        if api_key:
            data[CONF_API_KEY] = api_key
        options.pop(CONF_API_KEY, None)
        hass.config_entries.async_update_entry(
            config_entry, data=data, options=options, version=2
        )
        _LOGGER.info(
            "Migrated SiliconFlow TTS config entry to version 2; API key is data-only"
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up SiliconFlow TTS from a config entry."""
    desired_title = _desired_title(entry)
    if entry.title != desired_title:
        hass.config_entries.async_update_entry(entry, title=desired_title)
        _LOGGER.debug("Synchronized SiliconFlow TTS title to %s", desired_title)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the entry when its options change (new voice / model / speed).

    Home Assistant caches TTS audio under (engine, text, language, request
    options). The voice and speed live in our config entry, not in the request
    options, so a settings change would otherwise keep replaying the old audio
    from the cache. Drop the cache before reloading so the new settings take
    effect immediately.
    """
    try:
        await hass.services.async_call("tts", "clear_cache", {}, blocking=True)
    except Exception:  # noqa: BLE001 - a missing service must not block the reload
        _LOGGER.debug("Could not clear the TTS cache before reloading", exc_info=True)
    _LOGGER.debug("Options changed for %s, reloading", entry.entry_id)
    await hass.config_entries.async_reload(entry.entry_id)
