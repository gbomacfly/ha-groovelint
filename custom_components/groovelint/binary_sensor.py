"""Whether groovelint is busy, and whether something went wrong."""

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import GroovelintConfigEntry, GroovelintCoordinator
from .entity import GroovelintEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GroovelintConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the binary sensors."""
    async_add_entities(
        [GroovelintBusy(entry.runtime_data), GroovelintTrouble(entry.runtime_data)]
    )


class GroovelintBusy(GroovelintEntity, BinarySensorEntity):
    """On while groovelint scans or changes files."""

    _attr_translation_key = "busy"

    def __init__(self, coordinator: GroovelintCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, "busy")

    @property
    def is_on(self) -> bool:
        """Return whether something runs or waits."""
        return self.coordinator.data.status.busy

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return how far it is."""
        status = self.coordinator.data.status
        if not status.busy or not status.total:
            return None
        return {"done": status.done, "total": status.total}


class GroovelintTrouble(GroovelintEntity, BinarySensorEntity):
    """On if the last task had errors, for example because a drive is missing."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "errors"

    def __init__(self, coordinator: GroovelintCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, "errors")

    @property
    def is_on(self) -> bool:
        """Return whether there are errors."""
        return bool(self.coordinator.data.status.errors)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return the first errors. There can be one for every file."""
        errors = self.coordinator.data.status.errors
        return {"errors": list(errors[:10])} if errors else None
