---
id: projets.assistant-vocal
type: explanation
domain: projets
status: proposed
---

# Projet : assistant vocal

**Statut :** brainstorm en cours sur la cible. Une première étape fonctionne depuis le 16 décembre 2026 : le satellite ESPHome détecte « Okay Nabu », et Home Assistant enchaîne Whisper, un agent de conversation et Piper sur `lab-studio`. L'agent vocal, qui envoie seulement le prompt choisi et la conversation en cours à llama-server sur `lab-forge`, est écrit ; son premier déploiement reste à faire ([décision 007](../decisions/007-agent-vocal.md), [parcours vocal](../architecture/parcours-des-requetes.md#3-requête-vocale)).

## Étape actuelle : Home Assistant et l'agent vocal

- **Home Assistant porte encore la boucle vocale** : réception de l'audio, reconnaissance, synthèse et renvoi au satellite.
- **L'agent vocal est le point de branchement du harness.** Aujourd'hui, il appelle llama-server. Quand le harness existera, il l'appellera à la place, sans changer le reste de la chaîne.
- **Écart avec la piste retenue :** c'est encore Home Assistant, et non le harness, qui reçoit la voix. Le front vocal du harness (VAD, STT, identification du locuteur) reste à construire.

## Piste retenue : le harness pilote la boucle vocale

La voix arrive au harness. Il la transcrit, identifie qui parle, puis un routeur rapide choisit l'un des trois chemins : discussion, domotique ou travail. Home Assistant ne sert plus que d'exécuteur des actions domotiques, appelé par un connecteur du harness.

```mermaid
flowchart TD
    voix["Voix"] --> sat["Satellite · XVF3800 + XIAO"]
    sat --> front["Front vocal du harness<br/>VAD · STT · identification du locuteur"]
    front --> routeur["Routeur rapide<br/>petit LLM sur la 2060"]

    routeur -->|"discussion"| conv["Moteur de conversation<br/>LLM + TTS, puis speech-to-speech"]
    routeur -->|"domotique"| reflexD["LLM de réflexion"]
    routeur -->|"travail"| reflexT["LLM de réflexion"]

    reflexD --> connHA["Connecteur Home Assistant<br/>MCP ou REST"]
    connHA --> ha["Home Assistant exécute l'action"]
    reflexT --> outils["Outils du harness<br/>facture, notes, Git…"]

    conv --> tts["Réponse vocale · TTS"]
    ha --> tts
    outils --> tts
    tts --> sat
```

### Pourquoi

- **Comprendre avant de choisir.** Le routeur a besoin du texte. La transcription vient donc avant le choix du chemin, et elle est commune aux trois.
- **Home Assistant à sa place.** Son pipeline Assist n'apporte rien à la discussion : c'est la même chaîne STT, agent, TTS. Il reste utile pour exécuter les actions domotiques.
- **Un seul orchestrateur.** Le harness reste le point d'entrée unique, pour le texte comme pour la voix.

### Démarrage

Les trois chemins utilisent d'abord la même chaîne classique, avec le même STT et le même TTS. Le speech-to-speech remplacera plus tard le seul moteur de conversation.

### Points de vigilance

- **Changer de chemin en pleine conversation.** Il faut pouvoir revenir au routeur à tout moment, avec le même contexte pour les trois chemins.
- **Une seule voix.** Le speech-to-speech et le TTS classique ne doivent pas faire entendre deux voix différentes.
- **La 4090 n'est pas toujours disponible.** La discussion doit pouvoir se rabattre sur la chaîne classique.
- **Le speech-to-speech n'a pas d'outils.** Il doit pouvoir rendre la main au harness quand une action est nécessaire.
- **Le routeur se trompe parfois.** Il faut pouvoir rattraper une commande mal classée.

## Sujets restant à traiter

- Le satellite : le XIAO est sous ESPHome, avec le mot d'activation sur l'appareil. Restent à relever le projet ESPHome et sa version, le firmware du XVF3800, et à réserver son adresse dans le DHCP.
- Le réseau : Wi-Fi côté Homelab, sens des connexions, sécurité du flux audio.
- Les modèles et les GPU : ce qui tient sur la 2060, le repli quand `lab-forge` est indisponible, la qualité en français. Pistes et plan de mesure dans le [projet IA locale](ia-locale.md).
- L'identification du locuteur et les permissions.
- La latence et le confort de conversation.
- Le nettoyage de la doc et de l'existant sur `lab-studio`.

[Projets](index.md) · [Documentation du homelab](../index.md)
