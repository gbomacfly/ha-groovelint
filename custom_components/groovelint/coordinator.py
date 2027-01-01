"""Regularly gets the data from groovelint."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    GroovelintClient,
    GroovelintError,
    GroovelintKeyError,
    Rule,
    Statistics,
    Status,
    Summary,
)
from .const import DOMAIN, INTERVAL_BUSY, INTERVAL_IDLE, INTERVAL_STATISTICS, LOGGER

type GroovelintConfigEntry = ConfigEntry[GroovelintCoordinator]


@dataclass(frozen=True, slots=True, kw_only=True)
class GroovelintData:
    """What groovelint reported in the last update."""

    status: Status
    summary: Summary
    rules: dict[str, Rule]
    previews: int
    statistics: Statistics | None


class GroovelintCoordinator(DataUpdateCoordinator[GroovelintData]):
    """Gets the data for all entities."""

    config_entry: GroovelintConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: GroovelintConfigEntry,
        client: GroovelintClient,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=INTERVAL_IDLE,
        )
        self.client = client
        self._statistics_from: datetime | None = None

    async def _async_update_data(self) -> GroovelintData:
        try:
            status = await self.client.status()
            data = GroovelintData(
                status=status,
                summary=await self.client.summary(),
                rules=await self.client.rules(),
                previews=await self.client.previews(),
                statistics=await self._statistics(status),
            )
        except GroovelintKeyError as err:
            raise ConfigEntryAuthFailed(
                translation_domain=DOMAIN, translation_key="key_refused"
            ) from err
        except GroovelintError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        self.update_interval = INTERVAL_BUSY if status.busy else INTERVAL_IDLE
        return data

    async def _statistics(self, status: Status) -> Statistics | None:
        """Ask for them if they can have changed, otherwise return the last ones."""
        now = dt_util.utcnow()
        old = self._statistics_from
        if self.data and old:
            finished = self.data.status.busy and not status.busy
            if not finished and now - old < INTERVAL_STATISTICS:
                return self.data.statistics
        statistics = await self.client.statistics()
        self._statistics_from = now
        return statistics
