"""SiliconFlow TTS integration setup."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.TTS]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up SiliconFlow TTS from a config entry."""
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
