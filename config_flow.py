"""Config flow for the SiliconFlow TTS integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import async_validate
from .const import (
    CONF_API_KEY,
    CONF_MODEL,
    CONF_SPEED,
    CONF_VOICE,
    DEFAULT_MODEL,
    DEFAULT_SPEED,
    DEFAULT_VOICE,
    DOMAIN,
    MAX_SPEED,
    MIN_SPEED,
    PRESET_VOICES,
)


def _schema(defaults: dict[str, Any], include_api_key: bool = True) -> vol.Schema:
    """Build the form schema (API key only during initial setup)."""
    fields: dict[Any, Any] = {}
    if include_api_key:
        fields[
            vol.Required(
                CONF_API_KEY,
                default=defaults.get(CONF_API_KEY),
            )
        ] = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
    fields[
        vol.Required(
            CONF_MODEL,
            default=defaults.get(CONF_MODEL, DEFAULT_MODEL),
        )
    ] = TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT))
    fields[
        vol.Required(
            CONF_VOICE,
            default=defaults.get(CONF_VOICE, DEFAULT_VOICE),
        )
    ] = SelectSelector(
        SelectSelectorConfig(
            options=[{"value": k, "label": v} for k, v in PRESET_VOICES.items()],
            mode=SelectSelectorMode.DROPDOWN,
            custom_value=True,
        )
    )
    fields[
        vol.Required(
            CONF_SPEED,
            default=defaults.get(CONF_SPEED, DEFAULT_SPEED),
        )
    ] = NumberSelector(
        NumberSelectorConfig(
            min=MIN_SPEED,
            max=MAX_SPEED,
            step=0.05,
            mode=NumberSelectorMode.BOX,
        )
    )
    return vol.Schema(fields)


class SiliconFlowTTSConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the initial setup of SiliconFlow TTS."""

    VERSION = 2

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure API key, model, voice and speed."""
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input[CONF_API_KEY] = str(user_input[CONF_API_KEY]).strip()
            await self.async_set_unique_id(
                f"{user_input[CONF_MODEL]}:{user_input[CONF_VOICE]}"
            )
            self._abort_if_unique_id_configured()

            error = await async_validate(
                self.hass,
                user_input[CONF_API_KEY],
                user_input[CONF_MODEL],
                user_input[CONF_VOICE],
                user_input[CONF_SPEED],
            )
            if error:
                errors["base"] = error
            else:
                label = PRESET_VOICES.get(user_input[CONF_VOICE], user_input[CONF_VOICE])
                return self.async_create_entry(
                    title=f"SiliconFlow {label.split(' · ')[0]}",
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=_schema(user_input or {}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return SiliconFlowTTSOptionsFlow()


class SiliconFlowTTSOptionsFlow(OptionsFlow):
    """Allow changing voice / speed / model without re-adding the integration."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show and handle the options form."""
        errors: dict[str, str] = {}
        current = {**self.config_entry.data, **self.config_entry.options}

        if user_input is not None:
            api_key = str(
                self.config_entry.data.get(CONF_API_KEY)
                or self.config_entry.options.get(CONF_API_KEY)
                or ""
            ).strip()
            if not api_key:
                errors["base"] = "invalid_auth"
            else:
                error = await async_validate(
                    self.hass,
                    api_key,
                    user_input[CONF_MODEL],
                    user_input[CONF_VOICE],
                    user_input[CONF_SPEED],
                )
                if error:
                    errors["base"] = error
                else:
                    label = PRESET_VOICES.get(user_input[CONF_VOICE], user_input[CONF_VOICE])
                    new_title = f"SiliconFlow {label.split(' · ')[0]}"
                    # One options update: keep the entry unique_id stable and
                    # keep the API key in data only. The API key is not part of
                    # this form; rotate it by removing/re-adding the integration.
                    return self.async_create_entry(title=new_title, data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=_schema(
                current if user_input is None else user_input,
                include_api_key=False,
            ),
            errors=errors,
        )
