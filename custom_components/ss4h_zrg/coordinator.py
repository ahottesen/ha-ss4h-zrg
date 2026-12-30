"""Keeps the rain counter in step with the tip sensor and Home Assistant."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import STORAGE_SAVE_DELAY, TICK_INTERVAL
from .rain import RainCounter


class RainCoordinator:
    """Counts tips, saves the totals and tells the sensors when they change."""

    def __init__(
        self,
        hass: HomeAssistant,
        store: Store[dict[str, Any]],
        counter: RainCounter,
        tip_entity: str,
    ) -> None:
        self.hass = hass
        self.counter = counter
        self._store = store
        self._tip_entity = tip_entity
        self._listeners: list[Callable[[], None]] = []

    @callback
    def async_start(self, entry: ConfigEntry) -> None:
        """Listen for tips and run the minute tick until the entry unloads."""
        entry.async_on_unload(
            async_track_state_change_event(
                self.hass, [self._tip_entity], self._handle_tip_change
            )
        )
        entry.async_on_unload(
            async_track_time_interval(self.hass, self._handle_tick, TICK_INTERVAL)
        )

    @callback
    def async_add_listener(
        self, update_callback: Callable[[], None]
    ) -> Callable[[], None]:
        """Call `update_callback` whenever the totals change."""
        self._listeners.append(update_callback)

        @callback
        def remove_listener() -> None:
            if update_callback in self._listeners:
                self._listeners.remove(update_callback)

        return remove_listener

    async def async_save(self) -> None:
        """Write the totals to disk now."""
        await self._store.async_save(self.counter.to_dict())

    @callback
    def _handle_tip_change(self, event: Event[EventStateChangedData]) -> None:
        """Count one tip each time the sensor flips between on and off."""
        old_state = event.data["old_state"]
        new_state = event.data["new_state"]
        if old_state is None or new_state is None:
            return
        if {old_state.state, new_state.state} != {STATE_ON, STATE_OFF}:
            return

        now = dt_util.utcnow()
        self.counter.add_tip(now, self._today(now))
        self._store.async_delay_save(self.counter.to_dict, STORAGE_SAVE_DELAY)
        self._notify()

    @callback
    def _handle_tick(self, _now: datetime) -> None:
        """Roll over to a new day and drop old tips, once a minute."""
        now = dt_util.utcnow()
        self.counter.refresh(now, self._today(now))
        self._notify()

    @callback
    def _notify(self) -> None:
        for update_callback in list(self._listeners):
            update_callback()

    @staticmethod
    def _today(now: datetime) -> date:
        return dt_util.as_local(now).date()
