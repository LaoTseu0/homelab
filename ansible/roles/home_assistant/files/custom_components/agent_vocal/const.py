"""Constantes de l'intégration agent_vocal."""

import logging

DOMAIN = "agent_vocal"
LOGGER = logging.getLogger(__package__)

# Clés des réglages, saisis dans le formulaire de l'intégration.
CONF_URL = "url"  # Base de l'API compatible OpenAI, sans /chat/completions.
CONF_MODEL = "model"  # Nom du modèle annoncé par le serveur (/v1/models).
CONF_PROMPT = "prompt"  # Prompt système ; vide = aucun message système.
CONF_THINK = "think"  # Laisse le modèle réfléchir avant de répondre.
CONF_MAX_HISTORY = "max_history"  # Échanges précédents de la même conversation renvoyés au modèle.

# Valeurs proposées à la création.
DEFAULT_URL = "http://lab-forge.home.arpa:8080/v1"  # llama-server de lab-forge.
DEFAULT_MODEL = "qwen4-35b-a3b"  # llama_server_alias de lab-forge.
DEFAULT_PROMPT = (
    "Tu es un assistant vocal. Réponds en français, en une ou deux phrases courtes, "
    "sans markdown, sans liste et sans emoji : ta réponse est lue à voix haute."
)
DEFAULT_THINK = False  # La réflexion ajoute plusieurs secondes avant la première syllabe.
DEFAULT_MAX_HISTORY = 3  # Seulement dans une même conversation : chaque mot d'activation en ouvre une nouvelle.

REQUEST_TIMEOUT = 60  # Secondes accordées au modèle pour répondre.
CHECK_TIMEOUT = 10  # Secondes accordées à /models lors de la configuration.
