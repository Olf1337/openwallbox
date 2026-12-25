"""Config flow for the Elli / VW ID. Charger Connect (local) integration."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import ElliAuthError, ElliClient, ElliError
from .const import CONF_HOST, CONF_PASSWORD, DOMAIN, MODEL

STEP_USER = vol.Schema({vol.Required(CONF_HOST): str, vol.Required(CONF_PASSWORD): str})


class ElliConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the setup UI."""

    VERSION = 1

    def __init__(self) -> None:
        self._host: str | None = None

    async def _validate(self, host: str, password: str) -> tuple[dict | None, str | None]:
        """Return (sys_information, error_key)."""
        session = async_create_clientsession(self.hass, verify_ssl=False)
        client = ElliClient(session, host, password)
        try:
            info = await client.async_validate()
        except ElliAuthError:
            return None, "invalid_auth"
        except ElliError:
            return None, "cannot_connect"
        return info, None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            info, error = await self._validate(
                user_input[CONF_HOST], user_input[CONF_PASSWORD]
            )
            if error:
                errors["base"] = error
            else:
                serial = (info or {}).get("commboard_serial_number") or user_input[CONF_HOST]
                await self.async_set_unique_id(str(serial))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"{MODEL} ({serial})", data=user_input
                )
        return self.async_show_form(
            step_id="user", data_schema=STEP_USER, errors=errors
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        self._host = entry_data[CONF_HOST]
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            info, error = await self._validate(entry.data[CONF_HOST], user_input[CONF_PASSWORD])
            if error:
                errors["base"] = error
            else:
                return self.async_update_reload_and_abort(
                    entry, data={**entry.data, CONF_PASSWORD: user_input[CONF_PASSWORD]}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): str}),
            errors=errors,
            description_placeholders={"host": self._host or ""},
        )
