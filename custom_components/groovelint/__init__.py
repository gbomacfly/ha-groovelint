"""groovelint in Home Assistant: the state of your music library as entities."""

from homeassistant.const import CONF_API_KEY, CONF_URL, CONF_VERIFY_SSL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import GroovelintClient
from .coordinator import GroovelintConfigEntry, GroovelintCoordinator

PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: GroovelintConfigEntry) -> bool:
    """Set up a groovelint server."""
    session = async_get_clientsession(hass, verify_ssl=entry.data[CONF_VERIFY_SSL])
    client = GroovelintClient(
        session, entry.data[CONF_URL], entry.data.get(CONF_API_KEY)
    )
    coordinator = GroovelintCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: GroovelintConfigEntry) -> bool:
    """Unload a groovelint server."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
