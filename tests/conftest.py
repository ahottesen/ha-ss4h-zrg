"""Shared fixtures for the SS4H Zigbee Rain Gauge tests."""

from __future__ import annotations

import pytest
from homeassistant.const import STATE_OFF
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ss4h_zrg.const import (
    CONF_CALIBRATED_ML,
    CONF_FUNNEL_RADIUS_MM,
    CONF_TIP_ENTITY,
    DEFAULT_TITLE,
    DOMAIN,
)

TIP_ENTITY = "binary_sensor.rain_tip"


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load the integration from this repository."""


@pytest.fixture
async def config_entry(hass: HomeAssistant) -> MockConfigEntry:
    """A gauge calibrated to 4.9 ml per tip, with its tip sensor off."""
    hass.states.async_set(TIP_ENTITY, STATE_OFF)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=DEFAULT_TITLE,
        unique_id=TIP_ENTITY,
        data={
            CONF_TIP_ENTITY: TIP_ENTITY,
            CONF_CALIBRATED_ML: 4.9,
            CONF_FUNNEL_RADIUS_MM: 55.0,
        },
    )
    entry.add_to_hass(hass)
    return entry
