"""Setup screen: the HAVEZiT address and the connection key from Settings → Home Assistant."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_URL
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import HavezitApi, HavezitAuthError, HavezitError, normalise_url
from .const import CONF_KEY, DOMAIN


class HavezitConfigFlow(ConfigFlow, domain=DOMAIN):
    """One HAVEZiT server per entry."""

    VERSION = 1

    async def _check(self, url: str, key: str) -> tuple[dict[str, Any] | None, str | None]:
        try:
            return await HavezitApi(async_get_clientsession(self.hass), url, key).summary(), None
        except HavezitAuthError:
            return None, "invalid_auth"
        except HavezitError:
            return None, "cannot_connect"

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url = normalise_url(user_input[CONF_URL])
            await self.async_set_unique_id(url)
            self._abort_if_unique_id_configured()
            summary, error = await self._check(url, user_input[CONF_KEY])
            if summary is not None:
                return self.async_create_entry(
                    title=summary.get("household") or "HAVEZiT",
                    data={CONF_URL: url, CONF_KEY: user_input[CONF_KEY].strip()},
                )
            errors["base"] = error or "unknown"
        schema = vol.Schema({vol.Required(CONF_URL): str, vol.Required(CONF_KEY): str})
        return self.async_show_form(
            step_id="user", data_schema=self.add_suggested_values_to_schema(schema, user_input), errors=errors
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            summary, error = await self._check(entry.data[CONF_URL], user_input[CONF_KEY])
            if summary is not None:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_KEY: user_input[CONF_KEY].strip()})
            errors["base"] = error or "unknown"
        return self.async_show_form(
            step_id="reauth_confirm", data_schema=vol.Schema({vol.Required(CONF_KEY): str}), errors=errors
        )
