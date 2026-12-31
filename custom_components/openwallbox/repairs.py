"""What can be done right in a message under "Repairs" (made in watch.py): restart a wallbox without its energy manager."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.repairs import RepairsFlow
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResult
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN
from .watch import async_reboot


async def async_create_fix_flow(hass: HomeAssistant, issue_id: str, data: dict[str, Any] | None) -> RepairsFlow:
    return RestartFlow((data or {}).get("entry_id", ""))


class RestartFlow(RepairsFlow):
    """Says what to check, and restarts the wallbox after one more question."""

    def __init__(self, entry_id: str) -> None:
        self._entry_id = entry_id

    def _names(self) -> dict[str, str]:
        entry = self.hass.config_entries.async_get_entry(self._entry_id)
        return {"name": entry.title if entry else ""}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        return self.async_show_menu(step_id="init", menu_options=["restart", "ignore"], description_placeholders=self._names())

    async def async_step_restart(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        if user_input is None:
            return self.async_show_form(step_id="restart", data_schema=vol.Schema({}), description_placeholders=self._names())
        coordinator = self.hass.data.get(DOMAIN, {}).get(self._entry_id)
        if coordinator is None or not coordinator.last_update_success:
            return self.async_abort(reason="failed")
        if coordinator.network_busy:
            return self.async_abort(reason="busy")
        try:
            await async_reboot(self.hass, coordinator)
        except HomeAssistantError:
            return self.async_abort(reason="failed")
        return self.async_create_entry(data={})  # removes the message. It comes back if the restart did not help.

    async def async_step_ignore(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Home Assistant offers this by itself only for messages without a repair."""
        ir.async_ignore_issue(self.hass, DOMAIN, self.issue_id, True)
        return self.async_abort(reason="ignored")
