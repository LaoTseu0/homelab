---
id: architecture.parcours-des-requetes
type: explanation
domain: architecture
status: current
---

# Parcours des requêtes

Ce document décrit comment une requête traverse le homelab, de l’interface jusqu’au modèle. Les raisons de cette répartition sont dans la [décision 002](../decisions/002-repartition-des-roles.md). Les machines, les réseaux et les ports sont dans [Topologie logique](topologie-logique.md) et [Réseau](reseau.md).

L’architecture est en cours de montage. Chaque parcours indique son statut :

- **en place** : déployé par Ansible et observé ;
- **cible** : prévu, pas encore construit ;
- **à préciser** : choix pas encore fait.

## Vue d’ensemble

```mermaid
flowchart LR
    ui["Interface · à préciser"]
    sat["Satellite vocal · Wi-Fi"]

    subgraph studio["lab-studio · toujours allumé"]
        harness["Harness · cible"]
        ha["Home Assistant"]
        petit["Petit modèle · RTX 2060"]
    end

    subgraph forge["lab-forge · calcul sans état"]
        gros["llama.cpp · RTX 4090"]
    end

    subgraph nas["NAS · état"]
        git["Git · second cerveau"]
    end

    ui -->|"texte"| harness
    sat -->|"audio"| ha
    ha -->|"texte transcrit"| harness
    ha -->|"/v1 · agent vocal, en attendant le harness"| gros
    harness -->|"domotique"| ha
    harness -->|"/v1 · traitements légers"| petit
    harness -->|"/v1 · gros modèles"| gros
    harness -->|"lecture et écriture"| git
```

Les flèches indiquent qui initie l’échange. Tous les appels aux modèles utilisent l’API compatible OpenAI fournie directement par le moteur (`/v1/chat/completions`), sans passerelle.

## 1. Requête texte : travail et second cerveau

**Statut :** cible pour le harness, qui n’est pas déployé. Le moteur de `lab-forge` est en place depuis le 5 décembre 2026 : llama.cpp avec Qwen4-35B-A3B ([décision 006](../decisions/006-moteur-llm-de-lab-forge.md)), appelé pour l’instant à la main, depuis son interface web ou par `curl`.
**Déclencheur :** un prompt envoyé depuis l’interface, qui reste à préciser.

```mermaid
sequenceDiagram
    participant UI as Interface
    participant H as Harness · lab-studio
    participant G as Git · NAS
    participant L as llama.cpp · lab-forge
    UI->>H: prompt
    H->>G: lit les notes utiles
    H->>L: /v1/chat/completions
    L-->>H: réponse
    H-->>UI: réponse
    opt Notes modifiées
        H->>G: commit et push
    end
```

**Données :** le second cerveau est lu et écrit dans son dépôt Git du NAS. Le mode d’accès du harness (clone Git sur `lab-studio` ou montage Samba) reste à préciser. Rien n’est conservé sur `lab-forge`.
**Si `lab-forge` est indisponible, ou si llama-server est arrêté :** pas de gros modèle. Le harness renvoie une erreur, ou se rabat sur le petit modèle si la tâche le permet. Ce comportement reste à définir dans le harness.

## 2. Petit traitement

**Statut :** cible pour l’appel par le harness, suspendue. Ollama est arrêté depuis la [décision 009](../decisions/009-chaine-audio-de-la-2060.md) : la 2060 sert à la synthèse vocale. Ses modèles restent dans le volume, déclarés dans les [variables de lab-studio](../../ansible/host_vars/lab-studio.yml).
**Déclencheur :** une tâche légère décidée par le harness, comme un classement, un résumé court ou une commande domotique.

```mermaid
sequenceDiagram
    participant H as Harness · lab-studio
    participant P as Ollama · RTX 2060 · lab-studio
    H->>P: /v1/chat/completions
    P-->>H: réponse
```

**Données :** aucune donnée propre. Les modèles sont dans le volume Docker `ollama` de `lab-studio`.
**Limite :** 6 Gio de VRAM, soit des modèles d’environ 3 à 4 milliards de paramètres en quantification 4 bits.

## 3. Requête vocale

**Statut :** en place jusqu’à Home Assistant : le satellite ESPHome, Whisper et Piper fonctionnent depuis le 16 décembre 2026. L’agent vocal, qui envoie le texte à llama-server, est dans le rôle `home_assistant` depuis la même date ; son premier déploiement reste à faire. Le harness reste une cible : il remplacera llama-server comme destination de l’agent vocal ([projet assistant vocal](../projets/assistant-vocal.md), [décision 007](../decisions/007-agent-vocal.md)).
**Déclencheur :** « Okay Nabu », détecté par le satellite lui-même (microWakeWord).

```mermaid
sequenceDiagram
    participant S as Satellite · ESPHome
    participant HA as Home Assistant · lab-studio
    participant STT as Whisper · lab-studio
    participant A as Agent vocal · dans Home Assistant
    participant L as llama-server · lab-forge
    participant TTS as Piper · lab-studio
    S->>S: détection du mot d’activation
    S->>HA: audio de la commande · API ESPHome
    HA->>STT: audio
    STT-->>HA: texte
    HA->>A: texte, comme agent de conversation
    A->>L: /v1/chat/completions
    L-->>A: réponse
    A-->>HA: réponse texte
    HA->>TTS: réponse texte
    TTS-->>HA: audio
    HA-->>S: adresse de l’audio
    S->>HA: téléchargement de l’audio · HTTP 8123
```

**Assistant d’essai de la [décision 009](../decisions/009-chaine-audio-de-la-2060.md) :** même parcours, avec Parakeet à la place de Whisper, et Voix llama à la place de Piper. Voix llama envoie la réponse et l’extrait SIWIS à llama-server de `lab-studio`, qui synthétise sur la 2060. Les deux assistants coexistent jusqu’à la comparaison ; le satellite utilise celui qui est choisi sur lui.

```mermaid
sequenceDiagram
    participant HA as Home Assistant · lab-studio
    participant STT as Parakeet · CPU · lab-studio
    participant V as Voix llama · dans Home Assistant
    participant T as llama-server · Qwen3-TTS · RTX 2060
    HA->>STT: audio · Wyoming 10301
    STT-->>HA: texte
    Note over HA: agent vocal et llama-server de lab-forge, comme ci-dessus
    HA->>V: réponse texte
    V->>T: /tts · texte, langue et extrait SIWIS
    T-->>V: WAV 24 kHz
    V-->>HA: audio
```

**Ce que reçoit le modèle :** le prompt système réglé dans l’intégration, les derniers échanges de la conversation en cours (3 par défaut, texte seul), puis la phrase reconnue. Rien d’autre : ni outils, ni liste d’entités, ni instructions de Home Assistant. La réflexion du modèle est coupée par défaut (`enable_thinking: false`). Chaque mot d’activation ouvre une nouvelle conversation. La requête et la réponse brutes apparaissent dans le Débogage de l’assistant. Code : [agent_vocal](../../ansible/roles/home_assistant/files/custom_components/agent_vocal/conversation.py).
**Domotique :** l’agent vocal n’a pas d’outils et ne pilote aucun appareil. Une commande domotique n’aboutit que si l’assistant traite d’abord les phrases qu’il reconnaît (option « Préférer traiter les commandes localement »).
**Données :** la configuration de Home Assistant, dont ses assistants et ses intégrations, est dans son `.storage` sur `lab-studio` ([Configuration de Home Assistant](../exploitation/configuration-home-assistant.md)). La conservation éventuelle de l’audio ou des transcriptions reste à vérifier.
**Si `lab-forge` est indisponible, ou si llama-server est arrêté :** l’agent vocal répond « Le modèle ne répond pas. ». Le repli sur Ollama de la 2060 n’existe plus depuis l’arrêt d’Ollama ([décision 009](../decisions/009-chaine-audio-de-la-2060.md)).
**Si llama-server de `lab-studio` est arrêté :** l’assistant d’essai reste muet, et le Débogage montre l’échec de Voix llama. L’assistant Whisper et Piper continue de répondre.

## 4. Période d’essai sur `lab-forge`

**Statut :** en place pour la bascule à la main entre llama.cpp et Ollama, le bac à sable. Les autres moteurs (vLLM…) restent une cible.
**Déclencheur :** l’essai d’un autre modèle ou d’un autre moteur, décidé à la main.

Pendant un essai, l’inférence lourde habituelle n’est pas disponible. C’est un compromis accepté dans la [décision 002](../decisions/002-repartition-des-roles.md#compromis-acceptés-pour-linstant).

| Parcours | Pendant l’essai |
|---|---|
| 1. Requête texte | Indisponible avec le modèle habituel. Les réponses viennent du modèle en essai, ou le harness se rabat sur la 2060 |
| 2. Petit traitement | Inchangé |
| 3. Requête vocale | L’agent vocal répond avec le modèle en essai, s’il est servi sur le port 8080 sous le même nom ; sinon, il répond « Le modèle ne répond pas. » |

**Changer de modèle ou de moteur :** le harness appelle toujours l’API `/v1`. Seuls l’adresse ou le nom du modèle changent : port 8080 pour llama-server, 11434 pour Ollama, le bac à sable. Un autre moteur compatible OpenAI, comme vLLM, peut remplacer llama-server le temps de l’essai.
**Revenir à la production :** arrêter le moteur d’essai, puis redémarrer llama-server avec le modèle déclaré dans Ansible, selon la procédure [Moteurs de lab-forge](../exploitation/moteurs-de-lab-forge.md).

## À préciser

- L’interface utilisée pour les requêtes texte.
- Le harness : techno, dépôt et emplacement sur `lab-studio`.
- L’accès du harness au second cerveau : clone Git ou montage Samba.
- Le comportement du harness quand `lab-forge` ne répond pas.

**Pour vérifier** — `ansible/host_vars/lab-studio.yml`, `ansible/host_vars/lab-forge.yml`, `ansible/roles/home_assistant/files/custom_components/agent_vocal/`, `ansible/roles/home_assistant/files/custom_components/voix_llama/`.

[Architecture](index.md) · [Documentation du homelab](../index.md)
