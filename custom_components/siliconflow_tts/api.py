"""API helpers shared by the config flow and the TTS entity."""

from __future__ import annotations

import asyncio
import logging

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    API_URL,
    CONF_MODEL,
    CONF_SPEED,
    CONF_VOICE,
    MAX_AUDIO_BYTES,
    REQUEST_TIMEOUT,
    VOICE_SEPARATOR,
)

_LOGGER = logging.getLogger(__name__)


class SiliconFlowError(Exception):
    """Raised when the SiliconFlow speech API rejects a request."""

    def __init__(self, reason: str) -> None:
        """Store the human readable reason."""
        super().__init__(reason)
        self.reason = reason


def full_voice_id(model: str, voice: str) -> str:
    """Return the API voice id.

    System preset voices must be sent as ``<model>:<voice>``; a cloned voice id
    (which already contains a colon) is passed through untouched.
    """
    voice = (voice or "").strip()
    if VOICE_SEPARATOR in voice:
        return voice
    return f"{model}{VOICE_SEPARATOR}{voice}"


async def async_synthesize(
    hass: HomeAssistant,
    api_key: str,
    model: str,
    voice: str,
    speed: float,
    text: str,
) -> bytes:
    """Synthesize ``text`` and return the mp3 bytes."""
    session = async_get_clientsession(hass)
    payload = {
        "model": model,
        "voice": full_voice_id(model, voice),
        "input": text,
        "response_format": "mp3",
        "speed": speed,
        "stream": False,
    }
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            resp = await session.post(
                API_URL,
                json=payload,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
            )
            if resp.status != 200:
                # Do not log the response body: it can echo request/user text.
                raise SiliconFlowError(f"HTTP {resp.status}")
            if (
                resp.content_length is not None
                and resp.content_length > MAX_AUDIO_BYTES
            ):
                raise SiliconFlowError(
                    f"audio response too large ({resp.content_length} bytes)"
                )
            data = await resp.read()
    except TimeoutError as err:
        raise SiliconFlowError("timeout talking to SiliconFlow") from err
    except aiohttp.ClientError as err:
        raise SiliconFlowError(f"connection error: {err}") from err

    if len(data) < 64:
        raise SiliconFlowError(f"suspiciously small audio payload ({len(data)} bytes)")
    if len(data) > MAX_AUDIO_BYTES:
        raise SiliconFlowError(f"audio response too large ({len(data)} bytes)")
    return data


async def async_validate(
    hass: HomeAssistant, api_key: str, model: str, voice: str, speed: float
) -> str | None:
    """Smoke-test the credentials with a two character synthesis.

    Returns a config-flow error key, or ``None`` when everything works.
    """
    try:
        await async_synthesize(hass, api_key, model, voice, speed, "测试")
    except SiliconFlowError as err:
        reason = str(err)
        _LOGGER.debug("SiliconFlow validation failed: %s", reason)
        if "HTTP 401" in reason or "HTTP 403" in reason:
            return "invalid_auth"
        if "HTTP 404" in reason or "voice" in reason.lower():
            return "invalid_voice"
        if "HTTP 400" in reason:
            return "invalid_voice"
        return "cannot_connect"
    return None


__all__ = [
    "SiliconFlowError",
    "async_synthesize",
    "async_validate",
    "full_voice_id",
    "CONF_MODEL",
    "CONF_SPEED",
    "CONF_VOICE",
]
