"""Agent vocal : agent de conversation minimal pour Home Assistant.

Il transmet la phrase reconnue à kubo (harness serve), avec l'identifiant de la conversation.
Kubo garde l'historique, impose la persona, appelle le modèle et ses outils, puis rend la réponse finale.
Ni outils, ni liste d'entités, ni instructions ajoutées par Home Assistant.
"""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.CONVERSATION]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Crée l'entité de conversation de cette entrée."""
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Retire l'entité de conversation de cette entrée."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
