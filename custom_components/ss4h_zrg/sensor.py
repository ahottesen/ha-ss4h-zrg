"""Sensors for the SS4H Zigbee Rain Gauge."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfPrecipitationDepth
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import SS4HConfigEntry
from .const import DOMAIN
from .coordinator import RainCoordinator
from .rain import RainCounter


@dataclass(frozen=True, kw_only=True)
class SS4HSensorDescription(SensorEntityDescription):
    """Sensor description that also knows how to read its value."""

    value_fn: Callable[[RainCounter, datetime], float | int]


SENSORS: tuple[SS4HSensorDescription, ...] = (
    SS4HSensorDescription(
        key="total",
        translation_key="total",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=lambda counter, now: counter.total_mm,
    ),
    SS4HSensorDescription(
        key="today",
        translation_key="today",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=lambda counter, now: counter.today_mm(dt_util.as_local(now).date()),
    ),
    SS4HSensorDescription(
        key="last_hour",
        translation_key="last_hour",
        device_class=SensorDeviceClass.PRECIPITATION,
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda counter, now: counter.last_hour_mm(now),
    ),
    SS4HSensorDescription(
        key="tips",
        translation_key="tips",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda counter, now: counter.total_tips,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SS4HConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Create the rain sensors for one gauge."""
    coordinator = entry.runtime_data
    async_add_entities(
        [SS4HRainSensor(coordinator, description, entry) for description in SENSORS]
    )


class SS4HRainSensor(SensorEntity):
    """One figure from the rain counter, refreshed on every tip."""

    _attr_has_entity_name = True
    _attr_should_poll = False
    entity_description: SS4HSensorDescription

    def __init__(
        self,
        coordinator: RainCoordinator,
        description: SS4HSensorDescription,
        entry: SS4HConfigEntry,
    ) -> None:
        self.entity_description = description
        self._coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            model="SS4H-ZRG (DIY)",
        )

    @property
    def native_value(self) -> float | int:
        """Read the value at the current time."""
        return self.entity_description.value_fn(
            self._coordinator.counter, dt_util.utcnow()
        )

    async def async_added_to_hass(self) -> None:
        """Update the state whenever the counter changes."""
        self.async_on_remove(
            self._coordinator.async_add_listener(self.async_write_ha_state)
        )
