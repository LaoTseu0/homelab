"""Entité de conversation : transmet la phrase au modèle, sans rien y ajouter.

Requête envoyée à <url>/chat/completions :
  - le prompt système du formulaire, s'il n'est pas vide ;
  - les derniers échanges de la conversation en cours (max_history), texte seul ;
  - la phrase reconnue par la reconnaissance vocale.
La requête et la réponse brutes sont ajoutées à la trace, visible dans le Débogage de l'assistant.
"""

from __future__ import annotations

from typing import Any, Literal

import aiohttp

from homeassistant.components import conversation
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import intent
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import (
    CONF_MAX_HISTORY,
    CONF_MODEL,
    CONF_PROMPT,
    CONF_THINK,
    CONF_URL,
    DEFAULT_MAX_HISTORY,
    DOMAIN,
    LOGGER,
    REQUEST_TIMEOUT,
)

ERROR_SPEECH = "Le modèle ne répond pas."  # Phrase lue par la synthèse vocale en cas d'échec ; le détail va dans le journal.


class ModelError(Exception):
    """Le serveur du modèle n'a pas rendu de réponse exploitable."""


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
    """Agent de conversation qui ne parle qu'au modèle."""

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
        """Toutes les langues : le modèle répond dans celle de la phrase."""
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
        """Envoie la phrase au modèle et rend sa réponse à la synthèse vocale."""
        settings = {**self.entry.data, **self.entry.options}
        # user_input.extra_system_prompt (ajouté par certaines automatisations) est ignoré volontairement.
        request = {
            "model": settings[CONF_MODEL],
            "messages": _build_messages(settings, user_input, chat_log),
            "stream": False,
            "chat_template_kwargs": {"enable_thinking": bool(settings.get(CONF_THINK))},
        }
        conversation.async_conversation_trace_append(
            conversation.ConversationTraceEventType.AGENT_DETAIL, {"requete": request}
        )
        LOGGER.debug("Requête : %s", request)

        try:
            answer = await self._async_call_model(settings[CONF_URL], request)
            message = answer["choices"][0]["message"]
        except (ModelError, KeyError, IndexError, TypeError) as err:
            LOGGER.error("Échec de l'appel au modèle : %r", err)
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
            conversation.AssistantContent(
                agent_id=user_input.agent_id,
                content=(message.get("content") or "").strip(),
                thinking_content=message.get("reasoning_content") or None,
            )
        )
        return conversation.async_get_result_from_chat_log(user_input, chat_log)

    async def _async_call_model(self, url: str, request: dict[str, Any]) -> dict[str, Any]:
        """POST <url>/chat/completions ; lève ModelError si le serveur échoue."""
        try:
            async with async_get_clientsession(self.hass).post(
                f"{url.rstrip('/')}/chat/completions",
                json=request,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as response:
                if response.status != 200:
                    raise ModelError(f"HTTP {response.status} : {(await response.text())[:500]}")
                return await response.json()
        except (aiohttp.ClientError, TimeoutError) as err:
            raise ModelError(repr(err)) from err


def _build_messages(
    settings: dict[str, Any],
    user_input: conversation.ConversationInput,
    chat_log: conversation.ChatLog,
) -> list[dict[str, str]]:
    """Prompt système, derniers échanges de la conversation, puis la phrase reçue."""
    messages: list[dict[str, str]] = []
    if prompt := (settings.get(CONF_PROMPT) or "").strip():
        messages.append({"role": "system", "content": prompt})

    # Le chat log se termine par la phrase en cours, ajoutée par Home Assistant : elle est envoyée à part.
    previous = chat_log.content[:-1]
    exchanges = [
        {"role": content.role, "content": content.content}
        for content in previous
        if isinstance(content, (conversation.UserContent, conversation.AssistantContent))
        and content.content
    ]
    keep = int(settings.get(CONF_MAX_HISTORY, DEFAULT_MAX_HISTORY)) * 2  # Un échange = une question et une réponse.
    exchanges = exchanges[-keep:] if keep else []
    while exchanges and exchanges[0]["role"] != "user":  # L'historique commence par une question.
        exchanges.pop(0)
    messages.extend(exchanges)

    messages.append({"role": "user", "content": user_input.text})
    return messages
