"""Tests for counting tips and for the rain sensors, run inside Home Assistant."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.ss4h_zrg.const import (
    CONF_CALIBRATED_ML,
    CONF_FUNNEL_RADIUS_MM,
    CONF_TIP_ENTITY,
    DOMAIN,
)
from custom_components.ss4h_zrg.rain import depth_per_tip_mm

TIP_ENTITY = "binary_sensor.rain_tip"
MM_PER_TIP = depth_per_tip_mm(4.9, 55.0)
START = "2026-06-01T10:00:00+00:00"  # 12:00 in Oslo


async def flip(hass: HomeAssistant, state: str) -> None:
    """Change the tip sensor and let Home Assistant handle the event."""
    hass.states.async_set(TIP_ENTITY, state)
    await hass.async_block_till_done()


async def tick(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, delta: timedelta
) -> None:
    """Move the clock on and fire the scheduled minute tick."""
    freezer.tick(delta)
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


def sensor_id(hass: HomeAssistant, entry: MockConfigEntry, key: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_{key}"
    )
    assert entity_id is not None, key
    return entity_id


def value(hass: HomeAssistant, entry: MockConfigEntry, key: str) -> float:
    state = hass.states.get(sensor_id(hass, entry, key))
    assert state is not None
    return float(state.state)


def attributes(hass: HomeAssistant, entry: MockConfigEntry, key: str) -> dict[str, Any]:
    state = hass.states.get(sensor_id(hass, entry, key))
    assert state is not None
    return dict(state.attributes)


@pytest.fixture
async def gauge(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, config_entry: MockConfigEntry
) -> MockConfigEntry:
    """Set up the gauge at 12:00 in Oslo, which is where the tests start.

    The clock is frozen before setup. Moving it backwards later would leave
    the minute tick scheduled far in the future, so tests only move forward.
    """
    freezer.move_to(START)
    await hass.config.async_set_time_zone("Europe/Oslo")
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return config_entry


async def test_every_flip_counts_as_one_tip(
    hass: HomeAssistant, gauge: MockConfigEntry
) -> None:
    assert value(hass, gauge, "tips") == 0

    await flip(hass, STATE_ON)
    await flip(hass, STATE_OFF)
    await flip(hass, STATE_ON)

    assert value(hass, gauge, "tips") == 3
    assert value(hass, gauge, "total") == pytest.approx(3 * MM_PER_TIP, abs=1e-4)


async def test_rain_sensors_are_precipitation_in_mm(
    hass: HomeAssistant, gauge: MockConfigEntry
) -> None:
    attrs = attributes(hass, gauge, "total")
    assert attrs["unit_of_measurement"] == "mm"
    assert attrs["device_class"] == "precipitation"
    assert attrs["state_class"] == "total_increasing"


async def test_unavailable_is_not_a_tip(
    hass: HomeAssistant, gauge: MockConfigEntry
) -> None:
    await flip(hass, STATE_UNAVAILABLE)
    await flip(hass, STATE_ON)  # back from unavailable is not a flip we saw
    assert value(hass, gauge, "tips") == 0

    await flip(hass, STATE_OFF)  # on -> off is a real flip
    assert value(hass, gauge, "tips") == 1


async def test_today_and_last_hour_follow_the_clock(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, gauge: MockConfigEntry
) -> None:
    await flip(hass, STATE_ON)
    await flip(hass, STATE_OFF)
    assert value(hass, gauge, "today") == pytest.approx(2 * MM_PER_TIP, abs=1e-4)
    assert value(hass, gauge, "last_hour") == pytest.approx(2 * MM_PER_TIP, abs=1e-4)

    await tick(hass, freezer, timedelta(minutes=31))  # 12:31, still within the hour
    assert value(hass, gauge, "last_hour") == pytest.approx(2 * MM_PER_TIP, abs=1e-4)

    await tick(hass, freezer, timedelta(minutes=31))  # 13:02, the tips are old
    assert value(hass, gauge, "last_hour") == 0
    assert value(hass, gauge, "today") == pytest.approx(2 * MM_PER_TIP, abs=1e-4)


async def test_today_resets_at_local_midnight(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, gauge: MockConfigEntry
) -> None:
    freezer.move_to("2026-06-01T21:55:00+00:00")  # 23:55 in Oslo
    await flip(hass, STATE_ON)
    await flip(hass, STATE_OFF)
    assert value(hass, gauge, "today") == pytest.approx(2 * MM_PER_TIP, abs=1e-4)

    await tick(hass, freezer, timedelta(minutes=10))  # 00:05 on 2 June
    assert value(hass, gauge, "today") == 0
    assert value(hass, gauge, "total") == pytest.approx(2 * MM_PER_TIP, abs=1e-4)


async def test_totals_survive_a_restart(
    hass: HomeAssistant,
    gauge: MockConfigEntry,
    hass_storage: dict[str, Any],
) -> None:
    await flip(hass, STATE_ON)

    assert await hass.config_entries.async_unload(gauge.entry_id)
    await hass.async_block_till_done()
    assert hass_storage[f"{DOMAIN}.{gauge.entry_id}"]["data"]["total_tips"] == 1

    assert await hass.config_entries.async_setup(gauge.entry_id)
    await hass.async_block_till_done()
    assert value(hass, gauge, "tips") == 1
    assert value(hass, gauge, "total") == pytest.approx(MM_PER_TIP, abs=1e-4)


async def test_removing_the_gauge_deletes_its_totals(
    hass: HomeAssistant,
    gauge: MockConfigEntry,
    hass_storage: dict[str, Any],
) -> None:
    key = f"{DOMAIN}.{gauge.entry_id}"
    await flip(hass, STATE_ON)
    assert await hass.config_entries.async_unload(gauge.entry_id)  # saves the totals
    await hass.async_block_till_done()
    assert key in hass_storage

    await hass.config_entries.async_remove(gauge.entry_id)
    await hass.async_block_till_done()
    assert hass.config_entries.async_get_entry(gauge.entry_id) is None
    assert key not in hass_storage


async def test_new_calibration_applies_to_new_tips_only(
    hass: HomeAssistant, gauge: MockConfigEntry
) -> None:
    await flip(hass, STATE_ON)  # one tip at 4.9 ml

    hass.config_entries.async_update_entry(
        gauge,
        options={
            CONF_TIP_ENTITY: TIP_ENTITY,
            CONF_CALIBRATED_ML: 5.0,
            CONF_FUNNEL_RADIUS_MM: 55.0,
        },
    )
    await hass.async_block_till_done()  # the update listener reloads the gauge

    await flip(hass, STATE_OFF)  # one tip at 5.0 ml
    assert value(hass, gauge, "tips") == 2
    assert value(hass, gauge, "total") == pytest.approx(
        MM_PER_TIP + depth_per_tip_mm(5.0, 55.0), abs=1e-4
    )
