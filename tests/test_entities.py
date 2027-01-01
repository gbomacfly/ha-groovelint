"""Tests for the entities and how they are updated."""

from datetime import timedelta

import pytest
from homeassistant.components.button import DOMAIN as BUTTON
from homeassistant.components.button import SERVICE_PRESS
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.groovelint.const import CONF_APP, DOMAIN
from custom_components.groovelint.diagnostics import async_get_config_entry_diagnostics

from .conftest import OFF, answers


async def start(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Set up the integration."""
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def later(hass: HomeAssistant, seconds: int) -> None:
    """Let time pass."""
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done(wait_background_tasks=True)


def status(**changes: object) -> dict:
    """Return the answer of /status with changes."""
    return {"json": answers()["status"] | changes}


async def test_states(hass: HomeAssistant, serve, entry) -> None:
    """All numbers arrive."""
    serve()
    await start(hass, entry)
    values = {
        name: hass.states.get(f"sensor.groovelint_{name}").state
        for name in (
            "problems",
            "albums_with_problems",
            "waiting_previews",
            "tracks",
            "albums",
            "progress",
            "artists",
            "genres",
            "size",
            "playing_time",
        )
    }
    assert values == {
        "problems": "12",
        "albums_with_problems": "7",
        "waiting_previews": "1",
        "tracks": "1200",
        "albums": "90",
        "progress": "unknown",
        "artists": "40",
        "genres": "8",
        "size": "9.5",
        "playing_time": "5.0",
    }
    assert hass.states.get("binary_sensor.groovelint_busy").state == "off"
    assert hass.states.get("binary_sensor.groovelint_errors").state == "off"

    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_rules(hass: HomeAssistant, serve, entry) -> None:
    """There is a sensor for each rule, which is off until somebody wants it."""
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{entry.entry_id}_rule_cover-missing",
        config_entry=entry,
        suggested_object_id="covers",
        disabled_by=None,
    )
    serve()
    await start(hass, entry)
    state = hass.states.get("sensor.covers")
    assert state.state == "4"
    assert state.attributes["description"] == "No cover"
    other = registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_rule_year-differs"
    )
    assert registry.async_get(other).disabled_by is er.RegistryEntryDisabler.INTEGRATION

    # Another version of groovelint has other rules
    rule = {"name": "new-rule", "description": "New", "problems": 1}
    serve(rules={"json": {"items": [rule]}})
    await later(hass, 61)
    assert hass.states.get("sensor.covers").state == "unavailable"
    assert registry.async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_rule_new-rule"
    )


async def test_busy(hass: HomeAssistant, serve, entry, aioclient_mock) -> None:
    """During a task it asks more often, and afterwards for new statistics."""
    serve(status=status(busy=True, done=30, total=120))
    await start(hass, entry)
    state = hass.states.get("binary_sensor.groovelint_busy")
    assert state.state == "on"
    assert state.attributes["done"] == 30
    assert hass.states.get("sensor.groovelint_progress").state == "25"

    def asked() -> bool:
        return any(call[1].path.endswith("/statistics") for call in calls)

    calls = aioclient_mock.mock_calls
    serve(status=status(busy=True, done=60, total=120))
    await later(hass, 11)
    assert hass.states.get("sensor.groovelint_progress").state == "50"
    assert not asked()

    serve(status=status(errors=["/music/a.mp3: broken"]))
    await later(hass, 22)
    assert hass.states.get("binary_sensor.groovelint_busy").state == "off"
    state = hass.states.get("binary_sensor.groovelint_errors")
    assert state.state == "on"
    assert state.attributes["errors"] == ["/music/a.mp3: broken"]
    assert asked()


async def test_unavailable(hass: HomeAssistant, serve, entry) -> None:
    """If groovelint is away, the entities are unavailable until it is back."""
    serve()
    await start(hass, entry)
    serve(status={"status": 502})
    await later(hass, 61)
    assert hass.states.get("sensor.groovelint_tracks").state == "unavailable"
    serve()
    await later(hass, 122)
    assert hass.states.get("sensor.groovelint_tracks").state == "1200"


async def test_no_statistics(hass: HomeAssistant, serve, entry) -> None:
    """Without the statistics, their sensors are missing and the rest works."""
    serve(statistics=OFF)
    await start(hass, entry)
    assert hass.states.get("sensor.groovelint_artists") is None
    assert hass.states.get("sensor.groovelint_tracks").state == "1200"


@pytest.mark.parametrize(
    ("entity", "path"), [("scan_now", "scan"), ("back_up_now", "backup")]
)
async def test_buttons(
    hass: HomeAssistant, serve, entry, aioclient_mock, entity: str, path: str
) -> None:
    """The buttons start something, or say why not."""

    async def press() -> None:
        await hass.services.async_call(
            BUTTON,
            SERVICE_PRESS,
            {ATTR_ENTITY_ID: f"button.groovelint_{entity}"},
            blocking=True,
        )

    serve()
    await start(hass, entry)
    await press()
    posts = [call[1].path for call in aioclient_mock.mock_calls if call[0] == "POST"]
    assert posts == [f"/api/v1/{path}"]

    serve(**{path: {"status": 403, "json": {"message": "The key may only read"}}})
    with pytest.raises(HomeAssistantError, match="The key may only read"):
        await press()


@pytest.mark.parametrize(
    ("app", "url"),
    [
        (None, "http://music.example.com:3230"),
        ("abc_groovelint", "homeassistant://app/abc_groovelint"),
    ],
)
async def test_device(hass: HomeAssistant, serve, entry, app, url) -> None:
    """The device leads to the web UI."""
    serve()
    data = entry.data | ({CONF_APP: app} if app else {})
    hass.config_entries.async_update_entry(entry, data=data)
    await start(hass, entry)
    (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert device.configuration_url == url
    assert device.sw_version == "0.24.0"


async def test_diagnostics(hass: HomeAssistant, serve, entry) -> None:
    """Diagnostics help without giving away private data."""
    serve(status=status(errors=["/music/a.mp3: broken"]))
    await start(hass, entry)
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["errors"] == 1
    assert diagnostics["rules"] == {"cover-missing": 4, "year-differs": 0}
    text = str(diagnostics)
    for private in ("example.com", "test-key", "a.mp3"):
        assert private not in text
