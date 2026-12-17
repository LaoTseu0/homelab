"""Entité de conversation : transmet la phrase à kubo, qui rend sa réponse finale.

Requête envoyée à <url>/conversations/<conversation_id>/messages :
  - {"text": <phrase reconnue>}, rien d'autre.
Kubo (harness serve) garde l'historique de la conversation, impose la persona et son prompt système,
appelle le modèle et ses outils, puis rend {"text": <réponse finale>, "outcome": <issue du tour>}.
La requête et la réponse brutes sont ajoutées à la trace, visible dans le Débogage de l'assistant.
"""

from __future__ import annotations

from typing import Any, Literal
from urllib.parse import quote

import aiohttp

from homeassistant.components import conversation
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import intent
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_URL, DOMAIN, LOGGER, REQUEST_TIMEOUT

ERROR_SPEECH = "Le modèle ne répond pas."  # Phrase lue par la synthèse vocale en cas d'échec ; le détail va dans le journal.


class KuboError(Exception):
    """Kubo n'a pas rendu de réponse exploitable."""


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Crée l'entité de conversation de cette entrée."""
    async_add_entities([AgentVocalEntity(entry)])


class AgentVocalEntity(
    conversation.ConversationEntity, conversation.AbstractConversationAgent
):
    """Agent de conversation qui ne parle qu'à kubo."""

    _attr_has_entity_name = True
    _attr_name = None  # L'entité prend le nom de l'appareil : « Agent vocal ».
    _attr_supports_streaming = False  # Réponse entière, puis synthèse vocale.

    def __init__(self, entry: ConfigEntry) -> None:
        """Rattache l'entité à son entrée et à un appareil de type service."""
        self.entry = entry
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Homelab",
            model="Agent vocal",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def supported_languages(self) -> list[str] | Literal["*"]:
        """Toutes les langues : la persona de kubo décide de la langue de réponse."""
        return MATCH_ALL

    async def async_added_to_hass(self) -> None:
        """Déclare l'agent auprès de l'intégration conversation."""
        await super().async_added_to_hass()
        conversation.async_set_agent(self.hass, self.entry, self)

    async def async_will_remove_from_hass(self) -> None:
        """Retire l'agent de l'intégration conversation."""
        conversation.async_unset_agent(self.hass, self.entry)
        await super().async_will_remove_from_hass()

    async def _async_handle_message(
        self,
        user_input: conversation.ConversationInput,
        chat_log: conversation.ChatLog,
    ) -> conversation.ConversationResult:
        """Envoie la phrase à kubo et rend sa réponse finale à la synthèse vocale."""
        settings = {**self.entry.data, **self.entry.options}
        # Kubo garde l'historique : seule la phrase en cours part, avec l'identifiant de la conversation.
        # user_input.extra_system_prompt (ajouté par certaines automatisations) est ignoré volontairement.
        url = (
            f"{settings[CONF_URL].rstrip('/')}/conversations/"
            f"{quote(chat_log.conversation_id, safe='')}/messages"
        )
        request = {"text": user_input.text}
        conversation.async_conversation_trace_append(
            conversation.ConversationTraceEventType.AGENT_DETAIL, {"url": url, "requete": request}
        )
        LOGGER.debug("Requête vers %s : %s", url, request)

        try:
            answer = await self._async_call_kubo(url, request)
            text = answer["text"].strip()
            if not text:
                raise KuboError("Réponse vide.")
        except (KuboError, KeyError, TypeError, AttributeError, ValueError) as err:
            LOGGER.error("Échec de l'appel à kubo : %r", err)
            response = intent.IntentResponse(language=user_input.language)
            response.async_set_error(intent.IntentResponseErrorCode.FAILED_TO_HANDLE, ERROR_SPEECH)
            return conversation.ConversationResult(
                response=response, conversation_id=chat_log.conversation_id
            )

        conversation.async_conversation_trace_append(
            conversation.ConversationTraceEventType.AGENT_DETAIL, {"reponse": answer}
        )
        LOGGER.debug("Réponse : %s", answer)

        chat_log.async_add_assistant_content_without_tools(
            conversation.AssistantContent(agent_id=user_input.agent_id, content=text)
        )
        return conversation.async_get_result_from_chat_log(user_input, chat_log)

    async def _async_call_kubo(self, url: str, request: dict[str, Any]) -> dict[str, Any]:
        """POST de la phrase ; lève KuboError si kubo échoue ou ne répond pas à temps."""
        try:
            async with async_get_clientsession(self.hass).post(
                url,
                json=request,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as response:
                if response.status != 200:
                    raise KuboError(f"HTTP {response.status} : {(await response.text())[:500]}")
                return await response.json()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise KuboError(repr(err)) from err
