"""Constantes de l'intégration voix_llama."""

import logging

DOMAIN = "voix_llama"
LOGGER = logging.getLogger(__package__)

# Clés des réglages, saisis dans le formulaire de l'intégration.
CONF_URL = "url"  # Base de llama-server, sans /tts.
CONF_REFERENCE = "reference"  # Extrait de la voix à cloner, chemin vu par le conteneur Home Assistant.
CONF_LANGUAGE = "language"  # Langue par défaut, envoyée à llama-server dans le champ lang.

# Valeurs proposées à la création.
DEFAULT_URL = "http://lab-studio.home.arpa:8080"  # llama-server de lab-studio (Qwen3-TTS).
DEFAULT_REFERENCE = "/config/voix_llama/reference.wav"  # Extrait SIWIS déposé par Ansible dans la configuration.
DEFAULT_LANGUAGE = "fr"

# Langues de Qwen3-TTS (option --tts-lang de llama.cpp).
SUPPORTED_LANGUAGES = ["de", "en", "es", "fr", "it", "ja", "ko", "pt", "ru", "zh"]

REQUEST_TIMEOUT = 60  # Secondes accordées à la synthèse d'une réponse.
CHECK_TIMEOUT = 10  # Secondes accordées à /health lors de la configuration.
