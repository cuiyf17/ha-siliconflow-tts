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


def _schema(defaults: dict[str, Any]) -> vol.Schema:
    """Build the form schema (shared by the config and options flows)."""
    return vol.Schema(
        {
            vol.Required(
                CONF_API_KEY,
                default=defaults.get(CONF_API_KEY),
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
            vol.Required(
                CONF_MODEL,
                default=defaults.get(CONF_MODEL, DEFAULT_MODEL),
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
            vol.Required(
                CONF_VOICE,
                default=defaults.get(CONF_VOICE, DEFAULT_VOICE),
            ): SelectSelector(
                SelectSelectorConfig(
                    options=[{"value": k, "label": v} for k, v in PRESET_VOICES.items()],
                    mode=SelectSelectorMode.DROPDOWN,
                    custom_value=True,
                )
            ),
            vol.Required(
                CONF_SPEED,
                default=defaults.get(CONF_SPEED, DEFAULT_SPEED),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=MIN_SPEED,
                    max=MAX_SPEED,
                    step=0.05,
                    mode=NumberSelectorMode.BOX,
                )
            ),
        }
    )


class SiliconFlowTTSConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the initial setup of SiliconFlow TTS."""

    VERSION = 1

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
            user_input[CONF_API_KEY] = str(
                user_input.get(CONF_API_KEY) or current[CONF_API_KEY]
            ).strip()
            new_uid = f"{user_input[CONF_MODEL]}:{user_input[CONF_VOICE]}"
            conflict = any(
                e.entry_id != self.config_entry.entry_id and e.unique_id == new_uid
                for e in self.hass.config_entries.async_entries(DOMAIN)
            )
            if conflict:
                errors["base"] = "already_configured"
            else:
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
                    new_title = f"SiliconFlow {label.split(' · ')[0]}"
                    self.hass.config_entries.async_update_entry(
                        self.config_entry,
                        title=new_title,
                        unique_id=new_uid,
                    )
                    return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=_schema(current if user_input is None else user_input),
            errors=errors,
        )
