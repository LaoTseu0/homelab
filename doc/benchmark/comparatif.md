---
id: benchmark.comparatif
type: reference
domain: benchmark
status: current
---

# Comparatif des configurations LLM

Mesures relevées à la main, une section par configuration. Une configuration est un modèle, un quant et un jeu de réglages de llama-server ; ses valeurs sont celles du [catalogue des modèles](../../ansible/host_vars/lab-forge/modeles.yml) au moment de la mesure.

Comment relever chaque mesure :

- **Vitesse de génération et de lecture du prompt :** panneau 02 du tableau de bord [Brain](../exploitation/tableau-de-bord-homelab-brain.md), ou les lignes `prompt eval` et `eval` de `docker logs llama-server` en fin de requête.
- **VRAM :** `nvidia-smi --query-gpu=memory.used,memory.total --format=csv` sur `lab-forge`, modèle chargé.
- **Contexte utilisé :** `n_tokens` dans les logs, ou « ctx max vu » du panneau 02.

## Synthèse

| Config | Modèle et quant | Contexte | MTP | VRAM au repos | VRAM à contexte plein | Génération (tokens/s) | Lecture du prompt (tokens/s) | Remarque |
|---|---|---|---|---|---|---|---|---|
| A | Qwen4-35B-A3B UD-IQ4_XS | 32 768 | oui | | | ~190 | | Premier démarrage, 5 décembre 2026. 20,6 Go à ~11k tokens |
| B | Qwen4-35B-A3B UD-IQ4_XS | 65 536 | oui | | | | | |
| C | Qwen4-35B-A3B UD-IQ4_XS | 131 072 | oui | 23,5 Go | | ~165 | | 6 décembre 2026 |

## Config A — Qwen4-35B-A3B, 32k, MTP

- **Date :** 5 décembre 2026
- **Image :** `studio/llama-cpp@sha256:ff3ec44c…`
- **Réglages :** `--ctx-size 32768`, `--parallel 1`, MTP (`draft-mtp`, 2 tokens), table n-gram sur le CPU, échantillonnage thinking de Qwen

| Mesure | Contexte utilisé | Valeur | Remarque |
|---|---|---|---|
| Démarrage | | Validé | Modèle chargé, `/health` à 200, interface web et API `/v1` joignables depuis le PC admin |
| Génération | ~11k | ~190 tokens/s | Questions complexes, mode thinking |
| VRAM | ~11k | 20,6 Go sur 24 | La table n-gram reste en RAM |
| Qualité de mise en forme | | Très bonne | Impression, pas une mesure : chapitrage, tableaux et schémas bien choisis selon la question |

## Config B — Qwen4-35B-A3B, 64k, MTP

- **Date :**
- **Image :** `studio/llama-cpp@sha256:ff3ec44c…`
- **Réglages :** comme A, avec `--ctx-size 65536`

| Mesure | Contexte utilisé | Valeur | Remarque |
|---|---|---|---|
| VRAM au chargement | 0 | | |
| VRAM | ~32k | | |
| VRAM | ~64k | | Contexte plein |
| Génération | | | |
| Lecture du prompt | | | |

## Config C — Qwen4-35B-A3B, 128k, MTP

- **Date :** 6 décembre 2026
- **Image :** `studio/llama-cpp@sha256:ff3ec44c…`
- **Réglages :** comme A, avec `--ctx-size 131072`

| Mesure | Contexte utilisé | Valeur | Remarque |
|---|---|---|---|
| VRAM au chargement | 0 | 23,5 Go sur 24 | 0,5 Go de marge |
| VRAM | ~32k | | |
| VRAM | ~64k | | |
| VRAM | ~128k | | Contexte plein |
| Génération | | ~165 tokens/s | Contre ~190 en config A |
| Lecture du prompt | | | |

**Pour vérifier** — `ansible/host_vars/lab-forge/modeles.yml`.

[Documentation du homelab](../index.md)
