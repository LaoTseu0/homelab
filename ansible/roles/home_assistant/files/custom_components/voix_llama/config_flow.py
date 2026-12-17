"""Formulaire de la voix llama : création, puis modification par « Configurer »."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    CHECK_TIMEOUT,
    CONF_LANGUAGE,
    CONF_REFERENCE,
    CONF_URL,
    DEFAULT_LANGUAGE,
    DEFAULT_REFERENCE,
    DEFAULT_URL,
    DOMAIN,
    LOGGER,
    SUPPORTED_LANGUAGES,
)


def _schema(values: dict[str, Any]) -> vol.Schema:
    """Construit le formulaire, prérempli avec les valeurs actuelles."""
    return vol.Schema(
        {
            vol.Required(CONF_URL, default=values.get(CONF_URL, DEFAULT_URL)): TextSelector(
                TextSelectorConfig(type=TextSelectorType.URL)
            ),
            vol.Required(
                CONF_REFERENCE, default=values.get(CONF_REFERENCE, DEFAULT_REFERENCE)
            ): TextSelector(),
            vol.Required(
                CONF_LANGUAGE, default=values.get(CONF_LANGUAGE, DEFAULT_LANGUAGE)
            ): SelectSelector(SelectSelectorConfig(options=SUPPORTED_LANGUAGES)),
        }
    )


async def _async_check(hass: HomeAssistant, values: dict[str, Any]) -> str | None:
    """Vérifie l'extrait puis /health de llama-server ; renvoie une clé d'erreur, ou None."""
    if not await hass.async_add_executor_job(Path(values[CONF_REFERENCE]).is_file):
        LOGGER.warning("Extrait introuvable : %s", values[CONF_REFERENCE])
        return "reference_not_found"
    url = values[CONF_URL].rstrip("/")
    try:
        async with async_get_clientsession(hass).get(
            f"{url}/health",
            timeout=aiohttp.ClientTimeout(total=CHECK_TIMEOUT),
        ) as response:
            if response.status != 200:
                LOGGER.warning("%s/health a répondu %s", url, response.status)
                return "cannot_connect"
    except (aiohttp.ClientError, TimeoutError) as err:
        LOGGER.warning("%s/health injoignable : %r", url, err)
        return "cannot_connect"
    return None


class VoixLlamaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Création de la voix."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Affiche puis valide le formulaire de création."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if (error := await _async_check(self.hass, user_input)) is None:
                return self.async_create_entry(title="Voix llama", data=user_input)
            errors["base"] = error
        return self.async_show_form(
            step_id="user",
            data_schema=_schema(user_input or {}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> VoixLlamaOptionsFlow:
        """Formulaire ouvert par le bouton « Configurer »."""
        return VoixLlamaOptionsFlow()


class VoixLlamaOptionsFlow(OptionsFlowWithReload):
    """Modification des réglages ; l'intégration est rechargée et relit l'extrait à l'enregistrement."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Affiche puis valide le formulaire de modification."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if (error := await _async_check(self.hass, user_input)) is None:
                return self.async_create_entry(data=user_input)
            errors["base"] = error
        current = user_input or {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(current),
            errors=errors,
        )
