"""Voix llama : synthèse vocale de Home Assistant par l'endpoint /tts de llama-server.

Chaque phrase est envoyée avec l'extrait de la voix à cloner. Le modèle n'a pas de voix
à lui (Qwen3-TTS Base) et llama-server ne garde aucune voix d'une requête à l'autre.
L'extrait est lu une fois, au chargement de l'entrée.
"""

from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv

from .const import CONF_REFERENCE, DOMAIN

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.TTS]

type VoixLlamaConfigEntry = ConfigEntry[bytes]  # runtime_data : l'extrait, tel que lu sur le disque.


async def async_setup_entry(hass: HomeAssistant, entry: VoixLlamaConfigEntry) -> bool:
    """Lit l'extrait, puis crée l'entité de synthèse vocale."""
    path = Path({**entry.data, **entry.options}[CONF_REFERENCE])
    try:
        entry.runtime_data = await hass.async_add_executor_job(path.read_bytes)
    except OSError as err:
        # Réessayé plus tard par Home Assistant : le fichier peut arriver au prochain déploiement.
        raise ConfigEntryNotReady(f"Extrait illisible : {path} ({err})") from err
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: VoixLlamaConfigEntry) -> bool:
    """Retire l'entité de synthèse vocale."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
