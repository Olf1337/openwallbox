"""Config flow for the Elli / VW ID. Charger Connect (local) integration."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import ElliAuthError, ElliClient, ElliError
from .const import (
    CONF_CHARGE_POWER,
    CONF_HOST,
    CONF_NAME,
    CONF_PASSWORD,
    CONF_SESSION_ENERGY,
    CONF_VEHICLE_SOC,
    DEFAULT_NAME,
    DOMAIN,
)

STEP_USER = vol.Schema(
    {
        vol.Required(CONF_NAME): str,
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PASSWORD): str,
    }
)


def _sensor(device_class: str | None = None) -> selector.EntitySelector:
    config = selector.EntitySelectorConfig(domain="sensor")
    if device_class:
        config["device_class"] = device_class
    return selector.EntitySelector(config)


STEP_OPTIONS = vol.Schema(
    {
        vol.Optional(CONF_CHARGE_POWER): _sensor("power"),
        vol.Optional(CONF_VEHICLE_SOC): _sensor(),
        vol.Optional(CONF_SESSION_ENERGY): _sensor("energy"),
    }
)


class ElliConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the setup UI."""

    VERSION = 1

    def __init__(self) -> None:
        self._host: str | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return ElliOptionsFlow()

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
            # Before the login: adding the same address again must not cost an attempt.
            self._async_abort_entries_match({CONF_HOST: user_input[CONF_HOST]})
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
                    title=user_input[CONF_NAME], data=user_input
                )
        # The password is never filled in again: resending a wrong one costs an attempt.
        suggested = {CONF_NAME: self._next_name(), **(user_input or {})}
        suggested.pop(CONF_PASSWORD, None)
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                STEP_USER, suggested
            ),
            errors=errors,
        )

    def _next_name(self) -> str:
        """"Wallbox", then "Wallbox 2", "Wallbox 3" …"""
        count = len(self._async_current_entries()) + 1
        return DEFAULT_NAME if count == 1 else f"{DEFAULT_NAME} {count}"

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


class ElliOptionsFlow(OptionsFlow):
    """Link sensors with live charging values to this wallbox."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                STEP_OPTIONS, self.config_entry.options
            ),
        )
