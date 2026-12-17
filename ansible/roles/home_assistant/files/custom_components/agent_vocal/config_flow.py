"""Formulaire de l'agent vocal : création, puis modification par « Configurer »."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import CONF_URL, DEFAULT_URL, DOMAIN


def _schema(values: dict[str, Any]) -> vol.Schema:
    """Construit le formulaire, prérempli avec l'adresse actuelle."""
    return vol.Schema(
        {
            vol.Required(CONF_URL, default=values.get(CONF_URL, DEFAULT_URL)): TextSelector(
                TextSelectorConfig(type=TextSelectorType.URL)
            ),
        }
    )


class AgentVocalConfigFlow(ConfigFlow, domain=DOMAIN):
    """Création de l'agent."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Affiche puis enregistre le formulaire de création. Kubo n'a pas de route de contrôle."""
        if user_input is not None:
            return self.async_create_entry(title="Agent vocal", data=user_input)
        return self.async_show_form(step_id="user", data_schema=_schema({}))

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> AgentVocalOptionsFlow:
        """Formulaire ouvert par le bouton « Configurer »."""
        return AgentVocalOptionsFlow()


class AgentVocalOptionsFlow(OptionsFlowWithReload):
    """Modification de l'adresse ; l'intégration est rechargée à l'enregistrement."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Affiche puis enregistre le formulaire de modification."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(step_id="init", data_schema=_schema(current))
