"""Diagnostics to attach to a bug report, without data about the music."""

from dataclasses import asdict
from typing import Any

from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant

from .const import CONF_APP
from .coordinator import GroovelintConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: GroovelintConfigEntry
) -> dict[str, Any]:
    """Return diagnostics. No addresses, keys and file names, they are private."""
    coordinator = entry.runtime_data
    data = coordinator.data
    return {
        "has_key": bool(entry.data.get(CONF_API_KEY)),
        "is_app": bool(entry.data.get(CONF_APP)),
        "version": data.status.version,
        "busy": data.status.busy,
        # They name files
        "errors": len(data.status.errors),
        "last_update_success": coordinator.last_update_success,
        "summary": asdict(data.summary),
        "rules": {rule.name: rule.problems for rule in data.rules.values()},
        "previews": data.previews,
        "statistics": asdict(data.statistics) if data.statistics else None,
    }
