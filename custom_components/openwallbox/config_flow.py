"""Config flow for the Elli / VW ID. Charger Connect (local) integration."""
from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

import voluptuous as vol

from homeassistant.config_entries import (
    SOURCE_REAUTH,
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import ElliAuthError, ElliClient, ElliError
from .const import (
    CONF_CT_COILS,
    CONF_HOST,
    CONF_NAME,
    CONF_PASSWORD,
    DEFAULT_NAME,
    DOMAIN,
)

if TYPE_CHECKING:  # its place depends on the version of Home Assistant
    from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

# The wallbox announces itself for energy managers (EEBUS) under this name and its serial number.
ANNOUNCED = "Elli-Wallbox-"

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))  # hidden while typing

STEP_USER = vol.Schema(
    {
        vol.Required(CONF_NAME): str,
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PASSWORD): PASSWORD,
        vol.Optional(CONF_CT_COILS, default=False): bool,
    }
)

STEP_DISCOVERED = vol.Schema({key: kind for key, kind in STEP_USER.schema.items() if key != CONF_HOST})

STEP_RECONFIGURE = vol.Schema(
    {vol.Required(CONF_HOST): str, vol.Optional(CONF_PASSWORD): PASSWORD}
)


STEP_OPTIONS = vol.Schema(
    {
        vol.Optional(CONF_CT_COILS, default=False): bool,
    }
)


class ElliConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the setup UI."""

    VERSION = 1

    def __init__(self) -> None:
        self._host: str | None = None
        self._serial: str | None = None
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
            result, errors = await self._add(user_input)
            if result:
                return result
        return self._show_add("user", STEP_USER, user_input, errors)

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        """A wallbox announced itself in the network. Nothing is sent to it until the user enters the password."""
        if discovery_info.ip_address.version != 4:
            return self.async_abort(reason="no_ipv4")
        host = str(discovery_info.ip_address)
        serial = discovery_info.name.split(".")[0][len(ANNOUNCED):]
        entry = await self.async_set_unique_id(serial)
        self._async_abort_entries_match({CONF_HOST: host})
        if entry:
            if await self._is_lost(entry):
                self.hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_HOST: host})
                self.hass.config_entries.async_schedule_reload(entry.entry_id)
            return self.async_abort(reason="already_configured")
        self._host, self._serial = host, serial
        self.context["title_placeholders"] = {"name": f"{DEFAULT_NAME} {serial}"}
        return await self.async_step_discovered()

    async def _is_lost(self, entry: ConfigEntry) -> bool:
        """The wallbox no longer answers at its known address, and a login elsewhere would not repeat a refused password.

        One that still answers keeps its address: with cable and Wi-Fi it announces two.
        """
        if entry.state is ConfigEntryState.SETUP_RETRY:
            return True
        coordinator = self.hass.data.get(DOMAIN, {}).get(entry.entry_id)
        if entry.state is not ConfigEntryState.LOADED or not coordinator or coordinator.network_busy:
            return False
        await coordinator.async_refresh()
        return not coordinator.last_update_success and not coordinator.client.login_rejected

    async def async_step_discovered(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            result, errors = await self._add({**user_input, CONF_HOST: self._host})
            if result:
                return result
        return self._show_add(
            "discovered", STEP_DISCOVERED, user_input, errors, {"host": self._host or "", "serial": self._serial or ""}
        )

    async def _add(self, data: dict[str, Any]) -> tuple[ConfigFlowResult | None, dict[str, str]]:
        """Log in once and add the wallbox. Returns (result, errors)."""
        info, error = await self._validate(data[CONF_HOST], data[CONF_PASSWORD])
        if error:
            return None, {"base": error}
        serial = (info or {}).get("commboard_serial_number") or data[CONF_HOST]
        # The same wallbox may also wait among the discovered ones; adding it settles that.
        await self.async_set_unique_id(str(serial), raise_on_progress=False)
        self._abort_if_unique_id_configured()
        options = {CONF_CT_COILS: data[CONF_CT_COILS]}
        data = {key: value for key, value in data.items() if key != CONF_CT_COILS}
        return self.async_create_entry(title=data[CONF_NAME], data=data, options=options), {}

    @callback
    def _show_add(
        self, step: str, schema: vol.Schema, user_input: dict[str, Any] | None, errors: dict[str, str],
        placeholders: dict[str, str] | None = None,
    ) -> ConfigFlowResult:
        # The password is never filled in again: resending a wrong one costs an attempt.
        suggested = {CONF_NAME: self._next_name(), **(user_input or {})}
        suggested.pop(CONF_PASSWORD, None)
        return self.async_show_form(
            step_id=step, data_schema=self.add_suggested_values_to_schema(schema, suggested), errors=errors,
            description_placeholders=placeholders,
        )

    def _next_name(self) -> str:
        """"Wallbox", then "Wallbox 2", "Wallbox 3" …"""
        count = len(self._async_current_entries(include_ignore=False)) + 1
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
            data_schema=vol.Schema({vol.Required(CONF_PASSWORD): PASSWORD}),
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
    """Whether this wallbox has measuring coils. The charging values are linked on the page (commands.py)."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data={**self.config_entry.options, **user_input})
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                STEP_OPTIONS, self.config_entry.options
            ),
        )
