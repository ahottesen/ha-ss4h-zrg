"""The SS4H Zigbee Rain Gauge integration.

Counts the tips of a SS4H-ZRG tipping bucket. A Zigbee door sensor, mounted
on the bucket, changes state on every tip, and each tip becomes millimetres
of rain using the volume you measured during calibration.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import (
    CONF_CALIBRATED_ML,
    CONF_FUNNEL_RADIUS_MM,
    CONF_TIP_ENTITY,
    DOMAIN,
    STORAGE_VERSION,
)
from .coordinator import RainCoordinator
from .rain import RainCounter, depth_per_tip_mm

PLATFORMS: list[Platform] = [Platform.SENSOR]

type SS4HConfigEntry = ConfigEntry[RainCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: SS4HConfigEntry) -> bool:
    """Set up one rain gauge."""
    settings = {**entry.data, **entry.options}
    store: Store[dict[str, Any]] = Store(
        hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
    )
    counter = RainCounter.from_dict(
        await store.async_load(),
        depth_per_tip_mm(settings[CONF_CALIBRATED_ML], settings[CONF_FUNNEL_RADIUS_MM]),
    )

    coordinator = RainCoordinator(hass, store, counter, settings[CONF_TIP_ENTITY])
    coordinator.async_start(entry)
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SS4HConfigEntry) -> bool:
    """Unload a rain gauge and save its totals."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    await entry.runtime_data.async_save()
    return unload_ok


async def _async_options_updated(hass: HomeAssistant, entry: SS4HConfigEntry) -> None:
    """Reload so that a changed calibration takes effect."""
    await hass.config_entries.async_reload(entry.entry_id)
