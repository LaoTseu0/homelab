"""Formulaire de l'agent vocal : création, puis modification par « Configurer »."""

from __future__ import annotations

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
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    CHECK_TIMEOUT,
    CONF_MAX_HISTORY,
    CONF_MODEL,
    CONF_PROMPT,
    CONF_THINK,
    CONF_URL,
    DEFAULT_MAX_HISTORY,
    DEFAULT_MODEL,
    DEFAULT_PROMPT,
    DEFAULT_THINK,
    DEFAULT_URL,
    DOMAIN,
    LOGGER,
)


def _schema(values: dict[str, Any], creating: bool) -> vol.Schema:
    """Construit le formulaire, prérempli avec les valeurs actuelles."""
    # Le prompt est facultatif : un champ vidé doit rester vide, pas revenir au prompt proposé.
    prompt = values.get(CONF_PROMPT, DEFAULT_PROMPT if creating else "")
    return vol.Schema(
        {
            vol.Required(CONF_URL, default=values.get(CONF_URL, DEFAULT_URL)): TextSelector(
                TextSelectorConfig(type=TextSelectorType.URL)
            ),
            vol.Required(CONF_MODEL, default=values.get(CONF_MODEL, DEFAULT_MODEL)): TextSelector(),
            vol.Optional(CONF_PROMPT, description={"suggested_value": prompt}): TextSelector(
                TextSelectorConfig(multiline=True)
            ),
            vol.Required(CONF_THINK, default=values.get(CONF_THINK, DEFAULT_THINK)): BooleanSelector(),
            vol.Required(
                CONF_MAX_HISTORY, default=values.get(CONF_MAX_HISTORY, DEFAULT_MAX_HISTORY)
            ): NumberSelector(
                NumberSelectorConfig(min=0, max=20, step=1, mode=NumberSelectorMode.BOX)
            ),
        }
    )


async def _async_check_server(hass: HomeAssistant, url: str) -> str | None:
    """Vérifie que l'API répond sur /models ; renvoie une clé d'erreur, ou None."""
    try:
        async with async_get_clientsession(hass).get(
            f"{url.rstrip('/')}/models",
            timeout=aiohttp.ClientTimeout(total=CHECK_TIMEOUT),
        ) as response:
            if response.status != 200:
                LOGGER.warning("%s/models a répondu %s", url, response.status)
                return "cannot_connect"
    except (aiohttp.ClientError, TimeoutError) as err:
        LOGGER.warning("%s/models injoignable : %r", url, err)
        return "cannot_connect"
    return None


class AgentVocalConfigFlow(ConfigFlow, domain=DOMAIN):
    """Création de l'agent."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Affiche puis valide le formulaire de création."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if (error := await _async_check_server(self.hass, user_input[CONF_URL])) is None:
                return self.async_create_entry(title="Agent vocal", data=user_input)
            errors["base"] = error
        return self.async_show_form(
            step_id="user",
            data_schema=_schema(user_input or {}, creating=user_input is None),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> AgentVocalOptionsFlow:
        """Formulaire ouvert par le bouton « Configurer »."""
        return AgentVocalOptionsFlow()


class AgentVocalOptionsFlow(OptionsFlowWithReload):
    """Modification des réglages ; l'intégration est rechargée à l'enregistrement."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Affiche puis valide le formulaire de modification."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if (error := await _async_check_server(self.hass, user_input[CONF_URL])) is None:
                return self.async_create_entry(data=user_input)
            errors["base"] = error
        current = user_input or {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(current, creating=False),
            errors=errors,
        )
