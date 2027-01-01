"""Tests for the setup in the user interface."""

import aiohttp
import pytest
from homeassistant.config_entries import SOURCE_HASSIO, SOURCE_USER
from homeassistant.const import CONF_API_KEY, CONF_URL, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.hassio import HassioServiceInfo

from custom_components.groovelint.api import normalize_url
from custom_components.groovelint.const import CONF_APP, DOMAIN

from .conftest import OFF, URL

FORM = {CONF_URL: URL, CONF_VERIFY_SSL: True}
APP = HassioServiceInfo(
    config={"host": "music.example.com", "port": 3230},
    name="groovelint",
    slug="abc_groovelint",
    uuid="1234",
)
NO_KEY = {"status": 401, "json": {"error": "unauthorized", "message": "Log in"}}


@pytest.mark.parametrize(
    ("text", "url"),
    [
        ("192.0.2.1:3230", "http://192.0.2.1:3230"),
        (" http://music.example.com:3230/ ", "http://music.example.com:3230"),
        ("https://example.com/music/?a=b#c", "https://example.com/music"),
        ("http://[2001:db8::1]:3230", "http://[2001:db8::1]:3230"),
    ],
)
def test_normalize_url(text: str, url: str) -> None:
    """Addresses are accepted as people type them."""
    assert normalize_url(text) == url


@pytest.mark.parametrize("text", ["", "ftp://example.com", "http://", "http://a:port"])
def test_normalize_url_invalid(text: str) -> None:
    """Nonsense is refused."""
    with pytest.raises(ValueError):
        normalize_url(text)


async def test_setup(hass: HomeAssistant, serve) -> None:
    """A server can be added once."""
    serve()
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {CONF_URL: "music.example.com:3230/", CONF_VERIFY_SSL: True, CONF_API_KEY: " "},
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == FORM

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data=dict(FORM)
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.parametrize(
    ("answer", "errors"),
    [
        ({"exc": aiohttp.ClientConnectionError()}, {"base": "cannot_connect"}),
        ({"exc": TimeoutError()}, {"base": "cannot_connect"}),
        ({"status": 502}, {"base": "cannot_connect"}),
        (NO_KEY, {CONF_API_KEY: "key_missing"}),
        ({"status": 403, "json": {"message": "No"}}, {"base": "name_refused"}),
        (OFF, {"base": "api_switched_off"}),
        ({"status": 404}, {"base": "not_groovelint"}),
        ({"status": 302}, {"base": "not_groovelint"}),
        ({"text": "<html>"}, {"base": "not_groovelint"}),
        ({"json": {"a": 1}}, {"base": "not_groovelint"}),
        ({"json": [1]}, {"base": "not_groovelint"}),
    ],
)
async def test_errors(hass: HomeAssistant, serve, answer: dict, errors: dict) -> None:
    """Errors are explained, and it works after they are solved."""
    serve(status=answer)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data=dict(FORM)
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == errors

    serve()
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], dict(FORM)
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_key(hass: HomeAssistant, serve, aioclient_mock) -> None:
    """The key is sent, and a wrong one is called wrong."""
    serve(status=NO_KEY)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}, data=FORM | {CONF_API_KEY: "test-key"}
    )
    assert result["errors"] == {CONF_API_KEY: "key_unknown"}
    assert aioclient_mock.mock_calls[-1][3] == {"X-API-Key": "test-key"}


async def test_app(hass: HomeAssistant, serve) -> None:
    """The app is found by itself and can be added with one click."""
    serve()
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_HASSIO}, data=APP
    )
    assert result["step_id"] == "hassio_confirm"
    assert not result["data_schema"].schema
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == FORM | {CONF_APP: "abc_groovelint"}

    # Every start of the app announces it again, maybe at a new address
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_HASSIO}, data=APP
    )
    assert result["reason"] == "already_configured"


async def test_app_with_password(hass: HomeAssistant, serve) -> None:
    """A key is only asked for if it is needed."""
    serve(status=NO_KEY)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_HASSIO}, data=APP
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["errors"] == {CONF_API_KEY: "key_missing"}
    assert list(result["data_schema"].schema) == [CONF_API_KEY]
    # Another problem in between must not hide the field again
    serve(status={"status": 502})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_API_KEY: "test-key"}
    )
    assert result["errors"] == {"base": "cannot_connect"}
    assert list(result["data_schema"].schema) == [CONF_API_KEY]
    serve()
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_API_KEY: "test-key"}
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_API_KEY] == "test-key"


async def test_new_key(hass: HomeAssistant, serve, entry) -> None:
    """If the key is refused, Home Assistant asks for a new one."""
    serve(status=NO_KEY)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    (flow,) = hass.config_entries.flow.async_progress()
    assert flow["step_id"] == "reauth_confirm"
    serve()
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {CONF_API_KEY: "new-key"}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reauth_successful"
    assert entry.data == FORM | {CONF_API_KEY: "new-key"}


async def test_reconfigure(hass: HomeAssistant, serve, entry) -> None:
    """The address can be changed, and the key removed."""
    serve()
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: "nonsense://", CONF_VERIFY_SSL: True}
    )
    assert result["errors"] == {CONF_URL: "invalid_url"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_URL: URL, CONF_VERIFY_SSL: False}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert entry.data == {CONF_URL: URL, CONF_VERIFY_SSL: False}
