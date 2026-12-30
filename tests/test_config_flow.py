"""Tests for the setup flow and the options flow."""

from __future__ import annotations

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ss4h_zrg.const import (
    CONF_CALIBRATED_ML,
    CONF_FUNNEL_RADIUS_MM,
    CONF_TIP_ENTITY,
    DEFAULT_TITLE,
    DOMAIN,
)

TIP_ENTITY = "binary_sensor.rain_tip"
USER_INPUT = {
    CONF_TIP_ENTITY: TIP_ENTITY,
    CONF_CALIBRATED_ML: 4.9,
    CONF_FUNNEL_RADIUS_MM: 55.0,
}


async def test_setup_step_creates_the_gauge(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == DEFAULT_TITLE
    assert result["data"] == USER_INPUT


async def test_same_tip_sensor_cannot_be_added_twice(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], USER_INPUT
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_calibration_must_be_positive(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    with pytest.raises(InvalidData):
        await hass.config_entries.flow.async_configure(
            result["flow_id"], {**USER_INPUT, CONF_CALIBRATED_ML: 0}
        )


async def test_options_flow_changes_the_calibration(
    hass: HomeAssistant, config_entry: MockConfigEntry
) -> None:
    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**USER_INPUT, CONF_CALIBRATED_ML: 5.2}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert config_entry.options[CONF_CALIBRATED_ML] == 5.2
