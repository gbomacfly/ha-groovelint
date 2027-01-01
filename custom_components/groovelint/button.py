"""Buttons that start something in groovelint."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import GroovelintClient, GroovelintError
from .const import DOMAIN
from .coordinator import GroovelintConfigEntry, GroovelintCoordinator
from .entity import GroovelintEntity

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class GroovelintButtonDescription(ButtonEntityDescription):
    """Describes what a button does."""

    press: Callable[[GroovelintClient], Awaitable[None]]


BUTTONS = (
    GroovelintButtonDescription(
        key="scan", translation_key="scan", press=GroovelintClient.scan
    ),
    GroovelintButtonDescription(
        key="backup", translation_key="backup", press=GroovelintClient.backup
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GroovelintConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the buttons."""
    async_add_entities(
        GroovelintButton(entry.runtime_data, description) for description in BUTTONS
    )


class GroovelintButton(GroovelintEntity, ButtonEntity):
    """Starts a task."""

    entity_description: GroovelintButtonDescription

    def __init__(
        self,
        coordinator: GroovelintCoordinator,
        description: GroovelintButtonDescription,
    ) -> None:
        """Initialize the button."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        """Start the task and look at it soon."""
        try:
            await self.entity_description.press(self.coordinator.client)
        except GroovelintError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="not_started",
                translation_placeholders={"error": str(err)},
            ) from err
        await self.coordinator.async_request_refresh()
