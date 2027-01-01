"""Base for all entities."""

from homeassistant.const import CONF_URL
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from yarl import URL

from .const import CONF_APP, DOMAIN
from .coordinator import GroovelintCoordinator


class GroovelintEntity(CoordinatorEntity[GroovelintCoordinator]):
    """An entity of groovelint."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: GroovelintCoordinator, key: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        if app := entry.data.get(CONF_APP):
            # Browsers can't reach the address of the app, but Home Assistant shows it
            web_url = f"homeassistant://app/{app}"
        else:
            # Without the login data that an address can contain
            web_url = str(URL(entry.data[CONF_URL]).with_user(None))
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="groovelint",
            manufacturer="gbomacfly",
            sw_version=coordinator.data.status.version,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=web_url,
        )
