"""Entité de synthèse vocale : envoie la phrase et l'extrait de voix à llama-server.

Requête envoyée à <url>/tts, en multipart/form-data :
  - input : la phrase à dire ;
  - lang : la langue demandée par Home Assistant ;
  - speaker_ref : l'extrait WAV, tel quel, sans base64 ;
  - n_predict : le plafond de trames audio, au-delà des 512 par défaut de llama-server.
llama-server répond par un WAV (24 kHz, mono, 16 bits pour Qwen3-TTS), rendu tel quel à Home Assistant.
"""

from __future__ import annotations

from typing import Any

import aiohttp

from homeassistant.components.tts import TextToSpeechEntity, TtsAudioType
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import VoixLlamaConfigEntry
from .const import (
    CONF_LANGUAGE,
    CONF_URL,
    DOMAIN,
    LOGGER,
    MAX_AUDIO_FRAMES,
    REQUEST_TIMEOUT,
    SUPPORTED_LANGUAGES,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: VoixLlamaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Crée l'entité de synthèse vocale de cette entrée."""
    async_add_entities([VoixLlamaEntity(entry)])


class VoixLlamaEntity(TextToSpeechEntity):
    """Synthèse vocale par llama-server, avec la voix de l'extrait."""

    # Nom explicite : le composant tts refuse une entité sans nom (« TTS engine name is not set »),
    # ce qui arrive avec _attr_has_entity_name = True et _attr_name = None.
    _attr_supported_languages = SUPPORTED_LANGUAGES

    def __init__(self, entry: VoixLlamaConfigEntry) -> None:
        """Rattache l'entité à son entrée et à un appareil de type service."""
        settings = {**entry.data, **entry.options}
        self._url = settings[CONF_URL].rstrip("/")
        self._reference = entry.runtime_data
        self._attr_default_language = settings[CONF_LANGUAGE]
        self._attr_unique_id = entry.entry_id
        self._attr_name = entry.title  # « Voix llama ».
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Homelab",
            model="Voix llama",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_get_tts_audio(
        self, message: str, language: str, options: dict[str, Any]
    ) -> TtsAudioType:
        """POST <url>/tts ; renvoie ("wav", octets), ou (None, None) en cas d'échec."""
        form = aiohttp.FormData()
        form.add_field("input", message)
        form.add_field("lang", language)
        form.add_field("n_predict", str(MAX_AUDIO_FRAMES))
        form.add_field(
            "speaker_ref", self._reference, filename="reference.wav", content_type="audio/wav"
        )
        try:
            async with async_get_clientsession(self.hass).post(
                f"{self._url}/tts",
                data=form,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as response:
                if response.status != 200:
                    LOGGER.error(
                        "%s/tts a répondu %s : %s",
                        self._url,
                        response.status,
                        (await response.text())[:500],
                    )
                    return None, None
                return "wav", await response.read()
        except (aiohttp.ClientError, TimeoutError) as err:
            LOGGER.error("%s/tts injoignable : %r", self._url, err)
            return None, None
