"""Setup in the user interface."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_KEY, CONF_URL, CONF_VERIFY_SSL
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.helpers.service_info.hassio import HassioServiceInfo

from .api import (
    GroovelintClient,
    GroovelintError,
    GroovelintKeyError,
    GroovelintRefusedError,
    GroovelintResponseError,
    GroovelintSwitchedOffError,
    normalize_url,
)
from .const import CONF_APP, DOMAIN

KEY = {
    vol.Optional(CONF_API_KEY): TextSelector(
        TextSelectorConfig(type=TextSelectorType.PASSWORD)
    )
}
CONNECTION = {
    vol.Required(CONF_URL): str,
    **KEY,
    vol.Required(CONF_VERIFY_SSL, default=True): bool,
}


class GroovelintConfigFlow(ConfigFlow, domain=DOMAIN):
    """Asks for the address of groovelint, and for a key if it needs one."""

    VERSION = 1

    _app: dict[str, Any]
    _app_name: str
    _needs_key = False

    async def _check(self, data: dict[str, Any]) -> dict[str, str]:
        """Clean up the input and try it. Returns the errors to show."""
        key = data.pop(CONF_API_KEY, "").strip()
        if key:
            data[CONF_API_KEY] = key
        try:
            data[CONF_URL] = normalize_url(data[CONF_URL])
        except ValueError:
            return {CONF_URL: "invalid_url"}

        client = GroovelintClient(
            async_get_clientsession(self.hass, verify_ssl=data[CONF_VERIFY_SSL]),
            data[CONF_URL],
            key,
        )
        try:
            await client.status()
        except GroovelintKeyError:
            return {CONF_API_KEY: "key_unknown" if key else "key_missing"}
        except GroovelintRefusedError:
            return {"base": "name_refused"}
        except GroovelintSwitchedOffError:
            return {"base": "api_switched_off"}
        except GroovelintResponseError:
            return {"base": "not_groovelint"}
        except GroovelintError:
            return {"base": "cannot_connect"}
        return {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add a groovelint server."""
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._check(user_input)
            if not errors:
                self._async_abort_entries_match({CONF_URL: user_input[CONF_URL]})
                return self.async_create_entry(title="groovelint", data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(CONNECTION), user_input
            ),
            errors=errors,
        )

    async def async_step_hassio(
        self, discovery_info: HassioServiceInfo
    ) -> ConfigFlowResult:
        """Offer the groovelint that runs as an app in Home Assistant."""
        config = discovery_info.config
        url = f"http://{config['host']}:{config['port']}"
        await self.async_set_unique_id(discovery_info.uuid)
        self._abort_if_unique_id_configured(updates={CONF_URL: url})
        self._async_abort_entries_match({CONF_URL: url})
        self._app = {
            CONF_URL: url,
            CONF_VERIFY_SSL: True,
            CONF_APP: discovery_info.slug,
        }
        self._app_name = discovery_info.name
        return await self.async_step_hassio_confirm()

    async def async_step_hassio_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask before adding it. A key is only needed if groovelint has a password."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = self._app | user_input
            errors = await self._check(data)
            if not errors:
                return self.async_create_entry(title="groovelint", data=data)
            self._needs_key |= CONF_API_KEY in errors

        return self.async_show_form(
            step_id="hassio_confirm",
            data_schema=vol.Schema(KEY if self._needs_key else {}),
            description_placeholders={"app": self._app_name},
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Ask for a new key if groovelint refuses the present one."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the key."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {k: v for k, v in entry.data.items() if k != CONF_API_KEY}
            data |= user_input
            errors = await self._check(data)
            if not errors:
                return self.async_update_reload_and_abort(entry, data=data)

        return self.async_show_form(
            step_id="reauth_confirm", data_schema=vol.Schema(KEY), errors=errors
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address or the key."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await self._check(user_input)
            if not errors:
                if user_input[CONF_URL] != entry.data[CONF_URL]:
                    self._async_abort_entries_match({CONF_URL: user_input[CONF_URL]})
                elif app := entry.data.get(CONF_APP):
                    user_input[CONF_APP] = app
                return self.async_update_reload_and_abort(entry, data=user_input)

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(CONNECTION), user_input or entry.data
            ),
            errors=errors,
        )
