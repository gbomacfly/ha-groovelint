"""Numbers about the music library and its problems."""

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfInformation,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import GroovelintConfigEntry, GroovelintCoordinator, GroovelintData
from .entity import GroovelintEntity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class GroovelintSensorDescription(SensorEntityDescription):
    """Describes where a sensor gets its value from."""

    value: Callable[[GroovelintData], int | None]


def _progress(data: GroovelintData) -> int | None:
    status = data.status
    if not status.busy or not status.total:
        return None
    return min(100, status.done * 100 // status.total)


SENSORS = (
    GroovelintSensorDescription(
        key="problems",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda data: data.summary.problems,
    ),
    GroovelintSensorDescription(
        key="albums_with_problems",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda data: data.summary.albums_with_problems,
    ),
    GroovelintSensorDescription(
        key="previews",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda data: data.previews,
    ),
    GroovelintSensorDescription(
        key="tracks",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda data: data.summary.files,
    ),
    GroovelintSensorDescription(
        key="albums",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda data: data.summary.albums,
    ),
    GroovelintSensorDescription(
        key="progress",
        native_unit_of_measurement=PERCENTAGE,
        value=_progress,
    ),
)

# Missing if the statistics are switched off in groovelint
STATISTICS = (
    GroovelintSensorDescription(
        key="artists",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda data: data.statistics and data.statistics.artists,
    ),
    GroovelintSensorDescription(
        key="genres",
        state_class=SensorStateClass.MEASUREMENT,
        value=lambda data: data.statistics and data.statistics.genres,
    ),
    GroovelintSensorDescription(
        key="size",
        device_class=SensorDeviceClass.DATA_SIZE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfInformation.BYTES,
        suggested_unit_of_measurement=UnitOfInformation.GIGABYTES,
        suggested_display_precision=1,
        value=lambda data: data.statistics and data.statistics.size,
    ),
    GroovelintSensorDescription(
        key="duration",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.MILLISECONDS,
        suggested_unit_of_measurement=UnitOfTime.DAYS,
        suggested_display_precision=1,
        value=lambda data: data.statistics and data.statistics.duration,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GroovelintConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    coordinator = entry.runtime_data
    descriptions = SENSORS + (STATISTICS if coordinator.data.statistics else ())
    async_add_entities(
        GroovelintSensor(coordinator, description) for description in descriptions
    )

    known: set[str] = set()

    @callback
    def add_rules() -> None:
        """Add a sensor for every rule; a new version of groovelint can bring more."""
        new = coordinator.data.rules.keys() - known
        known.update(new)
        async_add_entities(
            GroovelintRuleSensor(coordinator, name) for name in sorted(new)
        )

    add_rules()
    entry.async_on_unload(coordinator.async_add_listener(add_rules))


class GroovelintSensor(GroovelintEntity, SensorEntity):
    """A number that groovelint knows."""

    entity_description: GroovelintSensorDescription

    def __init__(
        self,
        coordinator: GroovelintCoordinator,
        description: GroovelintSensorDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description
        self._attr_translation_key = description.key

    @property
    def native_value(self) -> int | None:
        """Return the number."""
        return self.entity_description.value(self.coordinator.data)


class GroovelintRuleSensor(GroovelintEntity, SensorEntity):
    """Counts the problems of one rule."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_translation_key = "rule"

    def __init__(self, coordinator: GroovelintCoordinator, rule: str) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, f"rule_{rule}")
        self._rule = rule
        self._attr_translation_placeholders = {"rule": rule}

    @property
    def available(self) -> bool:
        """Return whether groovelint still has this rule."""
        return super().available and self._rule in self.coordinator.data.rules

    @property
    def native_value(self) -> int:
        """Return the number of problems."""
        return self.coordinator.data.rules[self._rule].problems

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        """Return what the rule is about, as groovelint says it."""
        if not self.available:
            return {}
        return {"description": self.coordinator.data.rules[self._rule].description}
