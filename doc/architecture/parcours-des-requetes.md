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

**Statut :** cible pour l’appel par le harness. Ollama tourne déjà sur la 2060 de `lab-studio`, avec les modèles déclarés dans les [variables de lab-studio](../../ansible/host_vars/lab-studio.yml).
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

**Statut :** en révision. La chaîne Home Assistant, avec Whisper, Piper, openWakeWord et Ollama, est déployée sur `lab-studio`, mais aucun satellite ne l’utilise. Le satellite est désormais un appareil Wi-Fi autonome ([Machines](machines.md#satellite-vocal--prototype)). Ce parcours sera revu avec le [projet assistant vocal](../projets/assistant-vocal.md).
**Déclencheur :** le mot d’activation prononcé près du satellite.

```mermaid
sequenceDiagram
    participant S as Satellite · Wi-Fi
    participant HA as Home Assistant
    participant W as openWakeWord
    participant STT as Whisper
    participant H as Harness · cible
    participant TTS as Piper
    S->>HA: flux audio
    HA->>W: détection du mot d’activation
    HA->>STT: audio de la commande
    STT-->>HA: texte
    HA->>H: texte, comme agent de conversation
    H-->>HA: réponse texte
    opt Commande domotique
        H->>HA: action sur un appareil
    end
    HA->>TTS: réponse texte
    TTS-->>HA: audio
    HA-->>S: réponse audio
```

Le harness traite ensuite la requête comme au parcours 1 ou 2, selon le modèle nécessaire.
**Données :** la configuration de Home Assistant est dans son volume sur `lab-studio`. La conservation éventuelle de l’audio ou des transcriptions reste à vérifier.
**Si `lab-forge` est indisponible :** la voix reste utilisable avec le petit modèle de la 2060, puisque toute la chaîne est sur `lab-studio`.

## 4. Période d’essai sur `lab-forge`

**Statut :** en place pour la bascule à la main entre llama.cpp et Ollama, le bac à sable. Les autres moteurs (vLLM…) restent une cible.
**Déclencheur :** l’essai d’un autre modèle ou d’un autre moteur, décidé à la main.

Pendant un essai, l’inférence lourde habituelle n’est pas disponible. C’est un compromis accepté dans la [décision 002](../decisions/002-repartition-des-roles.md#compromis-acceptés-pour-linstant).

| Parcours | Pendant l’essai |
|---|---|
| 1. Requête texte | Indisponible avec le modèle habituel. Les réponses viennent du modèle en essai, ou le harness se rabat sur la 2060 |
| 2. Petit traitement | Inchangé |
| 3. Requête vocale | Inchangée si elle utilise le petit modèle |

**Changer de modèle ou de moteur :** le harness appelle toujours l’API `/v1`. Seuls l’adresse ou le nom du modèle changent : port 8080 pour llama-server, 11434 pour Ollama, le bac à sable. Un autre moteur compatible OpenAI, comme vLLM, peut remplacer llama-server le temps de l’essai.
**Revenir à la production :** arrêter le moteur d’essai, puis redémarrer llama-server avec le modèle déclaré dans Ansible, selon la procédure [Moteurs de lab-forge](../exploitation/moteurs-de-lab-forge.md).

## À préciser

- L’interface utilisée pour les requêtes texte.
- Le harness : techno, dépôt et emplacement sur `lab-studio`.
- L’accès du harness au second cerveau : clone Git ou montage Samba.
- L’agent de conversation actuellement configuré dans Home Assistant.
- Le comportement du harness quand `lab-forge` ne répond pas.

**Pour vérifier** — `ansible/host_vars/lab-studio.yml`, `ansible/host_vars/lab-forge.yml`.

[Architecture](index.md) · [Documentation du homelab](../index.md)
