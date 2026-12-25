"""Config flow for the Elli / VW ID. Charger Connect (local) integration."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_REAUTH,
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import ElliAuthError, ElliClient, ElliError
from .const import (
    CONF_CHARGE_POWER,
    CONF_CT_COILS,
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
        vol.Optional(CONF_CT_COILS, default=False): bool,
    }
)

STEP_RECONFIGURE = vol.Schema(
    {vol.Required(CONF_HOST): str, vol.Optional(CONF_PASSWORD): str}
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
        vol.Optional(CONF_CT_COILS, default=False): bool,
    }
)


class ElliConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the setup UI."""

    VERSION = 1

    def __init__(self) -> None:
        self._host: str | None = None
        # Address and password the wallbox already refused in this dialog.
        self._refused: set[tuple[str, str]] = set()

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
                data = dict(user_input)
                options = {CONF_CT_COILS: data.pop(CONF_CT_COILS)}
                return self.async_create_entry(title=data[CONF_NAME], data=data, options=options)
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
                return self._save_and_reload(entry, "reauth_successful", user_input[CONF_PASSWORD])
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): str}),
            errors=errors,
            description_placeholders={"host": self._host or ""},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address or the password; the wallbox keeps its entities and history."""
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            password = user_input.get(CONF_PASSWORD) or entry.data[CONF_PASSWORD]
            if host == entry.data[CONF_HOST] and not user_input.get(CONF_PASSWORD):
                return self.async_abort(reason="nothing_changed")
            # Everything that can be checked without a login comes first, each one may cost an attempt.
            if self._answers_another(entry, host):
                errors[CONF_HOST] = "address_in_use"
            elif (host, password) in self._refused:
                errors["base"] = "invalid_auth"
            else:
                info, error = await self._validate(host, password)
                if error:
                    errors["base"] = error
                    if error == "invalid_auth":
                        self._refused.add((host, password))
                elif not self._is_same_wallbox(entry, info or {}):
                    errors[CONF_HOST] = "wrong_wallbox"
                else:
                    return self._finish_reconfigure(entry, host, password)
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                STEP_RECONFIGURE,
                {CONF_HOST: (user_input or entry.data)[CONF_HOST]},
            ),
            errors=errors,
            description_placeholders={"name": entry.title},
        )

    def _answers_another(self, entry: ConfigEntry, host: str) -> bool:
        """Another configured wallbox is reachable there. If it is not, the two may have swapped addresses."""
        loaded = self.hass.data.get(DOMAIN, {})
        return any(
            other.data.get(CONF_HOST) == host
            and other.entry_id in loaded
            and loaded[other.entry_id].last_update_success
            for other in self._async_current_entries()
            if other.entry_id != entry.entry_id
        )

    @staticmethod
    def _is_same_wallbox(entry: ConfigEntry, info: dict) -> bool:
        """A wallbox without a serial number was added under its address, so it cannot be told apart."""
        if entry.unique_id in (None, entry.data[CONF_HOST]):
            return True
        return str(info.get("commboard_serial_number")) == entry.unique_id

    @callback
    def _finish_reconfigure(
        self, entry: ConfigEntry, host: str, password: str
    ) -> ConfigFlowResult:
        # The login worked, so a pending "enter the password again" is settled.
        for flow in list(entry.async_get_active_flows(self.hass, {SOURCE_REAUTH})):
            self.hass.config_entries.flow.async_abort(flow["flow_id"])
        by_address = entry.unique_id == entry.data[CONF_HOST]
        return self._save_and_reload(
            entry, "reconfigure_successful", password, host, host if by_address else entry.unique_id
        )

    @callback
    def _save_and_reload(
        self, entry: ConfigEntry, reason: str, password: str, host: str | None = None, unique_id: str | None = None
    ) -> ConfigFlowResult:
        """Like async_update_reload_and_abort, which newer versions report for entries with an update listener.

        The listener of this integration only refreshes the page, so the reload has to be scheduled here.
        """
        self.hass.config_entries.async_update_entry(
            entry,
            unique_id=unique_id or entry.unique_id,
            data={**entry.data, CONF_HOST: host or entry.data[CONF_HOST], CONF_PASSWORD: password},
        )
        self.hass.config_entries.async_schedule_reload(entry.entry_id)
        return self.async_abort(reason=reason)


class ElliOptionsFlow(OptionsFlow):
    """Link sensors with live charging values to this wallbox, and say whether it measures the phases."""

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
