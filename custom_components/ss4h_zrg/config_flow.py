"""Config flow and options flow for the SS4H Zigbee Rain Gauge."""

from __future__ import annotations

from typing import Any

import probatio
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
)

from .const import (
    CONF_CALIBRATED_ML,
    CONF_FUNNEL_RADIUS_MM,
    CONF_TIP_ENTITY,
    DEFAULT_CALIBRATED_ML,
    DEFAULT_FUNNEL_RADIUS_MM,
    DEFAULT_TITLE,
    DOMAIN,
)


def _settings_schema() -> probatio.Schema:
    """Fields shared by the setup step and the options step."""
    return probatio.Schema(
        {
            probatio.Required(CONF_TIP_ENTITY): EntitySelector(
                EntitySelectorConfig(domain="binary_sensor")
            ),
            probatio.Required(
                CONF_CALIBRATED_ML, default=DEFAULT_CALIBRATED_ML
            ): NumberSelector(
                NumberSelectorConfig(
                    min=0.5,
                    max=50,
                    step=0.01,
                    unit_of_measurement="ml",
                    mode=NumberSelectorMode.BOX,
                )
            ),
            probatio.Required(
                CONF_FUNNEL_RADIUS_MM, default=DEFAULT_FUNNEL_RADIUS_MM
            ): NumberSelector(
                NumberSelectorConfig(
                    min=10,
                    max=300,
                    step=0.1,
                    unit_of_measurement="mm",
                    mode=NumberSelectorMode.BOX,
                )
            ),
        }
    )


class SS4HConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a rain gauge from its tipping-bucket sensor."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the tip sensor and the measured calibration."""
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_TIP_ENTITY])
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=DEFAULT_TITLE, data=user_input)

        return self.async_show_form(step_id="user", data_schema=_settings_schema())

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> SS4HOptionsFlow:
        """Return the flow that changes settings after setup."""
        return SS4HOptionsFlow()


class SS4HOptionsFlow(OptionsFlow):
    """Change the calibration or the tip sensor without adding a new gauge."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the current settings and save the new ones."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        current = {**self.config_entry.data, **self.config_entry.options}
        schema = self.add_suggested_values_to_schema(_settings_schema(), current)
        return self.async_show_form(step_id="init", data_schema=schema)
