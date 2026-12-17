"""Constantes de l'intégration agent_vocal."""

import logging

DOMAIN = "agent_vocal"
LOGGER = logging.getLogger(__package__)

# Clé du seul réglage, saisi dans le formulaire de l'intégration.
CONF_URL = "url"  # Adresse de harness serve (kubo), sans /conversations.

# Valeur proposée à la création.
DEFAULT_URL = "http://127.0.0.1:8790"  # harness serve sur lab-studio, publié sur la boucle locale de l'hôte.

REQUEST_TIMEOUT = 60  # Secondes accordées à kubo pour rendre la réponse finale, outils compris.
