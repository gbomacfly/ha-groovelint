"""Shared test fixtures."""

from collections.abc import Callable
from typing import Any

import pytest
from homeassistant.const import CONF_API_KEY, CONF_URL, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.groovelint.const import DOMAIN

URL = "http://music.example.com:3230"
OFF = {"status": 404, "json": {"error": "not-found", "message": "Switched off"}}


def answers() -> dict[str, Any]:
    """Return what the API answers, by path."""
    return {
        "status": {
            "version": "0.24.0",
            "busy": False,
            "jobs": [],
            "done": 0,
            "total": 0,
            "text": "",
            "change": None,
            "errors": [],
        },
        "summary": {
            "files": 1200,
            "albums": 90,
            "albums_with_problems": 7,
            "problems": 12,
            "by_rule": {"cover-missing": 4},
        },
        "rules": {
            "items": [
                {"name": "cover-missing", "description": "No cover", "problems": 4},
                {"name": "year-differs", "description": "Two years", "problems": 0},
            ]
        },
        "changes?limit=100": {
            "items": [
                {"preview": True, "busy": False, "by_status": {"planned": 3}},
                {"preview": True, "busy": False, "by_status": {"planned": 0}},
                {"preview": True, "busy": True, "by_status": {"planned": 2}},
                {"preview": False, "busy": False, "by_status": {"planned": 1}},
            ]
        },
        "statistics": {
            "collection": {
                "artists": 40,
                "genres": 8,
                "total": {"tracks": 1200, "ms": 432_000_000, "bytes": 9_500_000_000},
            }
        },
    }


@pytest.fixture(autouse=True)
def _enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load this integration in all tests."""


@pytest.fixture
def serve(aioclient_mock: AiohttpClientMocker) -> Callable[..., None]:
    """Let a pretended groovelint answer; the arguments replace whole answers."""

    def serve(**changes: dict[str, Any]) -> None:
        aioclient_mock.clear_requests()
        for path, data in answers().items():
            answer = changes.get(path.partition("?")[0], {"json": data})
            aioclient_mock.get(f"{URL}/api/v1/{path}", **answer)
        for path in ("scan", "backup"):
            answer = changes.get(path, {"status": 202, "json": {"started": True}})
            aioclient_mock.post(f"{URL}/api/v1/{path}", **answer)

    return serve


@pytest.fixture
def entry(hass: HomeAssistant) -> MockConfigEntry:
    """Return a configured server."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="groovelint",
        data={CONF_URL: URL, CONF_VERIFY_SSL: True, CONF_API_KEY: "test-key"},
    )
    entry.add_to_hass(hass)
    return entry
