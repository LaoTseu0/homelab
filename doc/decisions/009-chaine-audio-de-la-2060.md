---
id: decisions.009-chaine-audio-de-la-2060
type: decision
domain: decisions
status: accepted
---

# 009 — Faire la voix de lab-studio avec Parakeet, Qwen3-TTS dans llama.cpp et une intégration maison

**Statut :** expérimental. Écrit et déployé le 17 décembre 2026, en essai à côté de Whisper et Piper.
**Date :** décembre 2026.

## Contexte

- La [décision 008](008-voix-de-synthese.md) réserve la RTX 2060 (6 Go) de `lab-studio` à la voix, avec la voix SIWIS. Le routeur Qwen3-4B d’Ollama n’y est plus prévu, et Ollama ne sert plus.
- Home Assistant parle Wyoming à ses moteurs de voix. llama-server parle HTTP : `/tts` et `/v1/audio/speech`.
- **Qwen3-TTS 1.7B Base n’a aucune voix à lui.** Il clone la voix d’un extrait. llama-server ne garde aucune voix d’une requête à l’autre : `--tts-speaker-file` n’existe que dans l’outil `llama-tts`. L’extrait doit donc accompagner chaque requête.
- **Le mmproj Q8_0 de ggml-org ne fait pas le mode ICL** (clonage avec la transcription de l’extrait). Le clonage passe par l’empreinte vocale seule, calculée à chaque requête à partir de l’extrait.

## Mesures du 17 décembre 2026 sur `lab-studio`

Avec l’image `studio/llama-cpp` de `lab-forge` (build du 4 décembre 2026), les options exactes du rôle `llama_server`, et l’extrait SIWIS `siwis-reference-01.wav` (17 s, 833 Ko) joint en multipart :

| Mesure | Résultat |
|---|---|
| 1re requête `/tts` d’un conteneur neuf | 76,8 s |
| Requêtes suivantes, phrase de 5 s d’audio | 1,7 s |
| Audio rendu | WAV 24 kHz, mono, 16 bits |
| VRAM de llama-server | 3,8 Go sur 6 |
| Préchauffage sans extrait, puis 1re requête avec extrait | 59,7 s, puis encore 16,8 s |
| Conteneur redémarré (`docker restart`) | 1,8 s dès la 1re requête |

Les 76 s viennent de la compilation à la volée des noyaux CUDA pour la 2060 : leur cache (118 Mo dans `/root/.nv`) vit dans le conteneur. Il survit à un redémarrage, pas à une recréation.

Parakeet v3 en int8, sur le CPU, avec `onnx-asr` 0.11.0 (image `wyoming-onnx-asr` v0.7.0) :

| Mesure | Résultat |
|---|---|
| Extrait SIWIS de 17 s | transcrit mot pour mot en 1,7 s |
| Phrases de Qwen3-TTS de 5 s | transcrites sans faute en 0,45 s |
| Mémoire du conteneur | 1,4 Gio |
| Fichiers de la révision `52f237ef` du dépôt ONNX (17 décembre 2026) | transcription vide ou absurde |
| Fichiers de la révision `96a516af` (février 2026) | transcription correcte |

Cause probable de l’écart : la révision `52f237ef` fait partie d’un nouvel export du modèle, publié les 16 et 17 décembre 2026, et non d’une copie abîmée :

- La fiche du dépôt annonce une meilleure précision, un int8 refait et des fichiers fp16 pour CUDA.
- Elle renvoie vers l’export précédent, rangé sous l’étiquette `onnx-asr-v0.13`. Les fichiers de `96a516af` en font partie.
- Le nouvel export vise donc une version d’`onnx-asr` postérieure à 0.13. L’image embarque 0.11.0, et la dernière version publiée sur PyPI, le 17 décembre 2026, est 0.13.0.

## Options examinées

- **Passerelle [wyoming_openai](https://github.com/roryeckel/wyoming_openai) vers `/v1/audio/speech`**, l’extrait passé par `TTS_EXTRA_BODY`. Écartée.
  - Une variable d’environnement Linux ne dépasse pas 128 Kio. Il aurait fallu réduire l’extrait à environ 12 s en MP3.
  - C’est une image de plus à publier et à suivre.
- **Une passerelle Wyoming maison, dans son propre conteneur.** Écartée : une image à construire, alors que le dépôt sait déjà ajouter du code à Home Assistant.
- **Pocket TTS, avec la voix SIWIS calculée une fois et rangée dans le mmproj** (`--tts-voice siwis`). Plus d’extrait à envoyer, mais pas encore comparé à l’oreille avec Qwen3-TTS. Reste une piste.
- **Qwen3-TTS en PyTorch.** Écarté : environ 4,5 Go en fp16 pour la 1.7B, et pas de bf16 natif sur la 2060.
- **Parakeet sur le GPU** (image `tboby/wyoming-onnx-asr-gpu`). Écarté : le CPU transcrit 17 s de parole en 1,7 s, et le fork retenu ne publie pas d’image GPU.

## Choix et motif

- **Reconnaissance : Parakeet TDT 0.6B v3 en ONNX int8, sur le CPU**, servi en Wyoming par [`alceasan/wyoming-onnx-asr`](https://github.com/alceasan/wyoming-onnx-asr) v0.7.0. Ce fork envoie toutes les langues au modèle multilingue, sans repli silencieux vers l’anglais.
  - Le modèle est monté en lecture seule : rien n’est téléchargé.
  - Ses fichiers sont figés à la révision `96a516af`, et le rôle `home_assistant` vérifie leurs sommes SHA-256.
- **Synthèse : Qwen3-TTS 1.7B Base, GGUF Q8_0 et son mmproj Q8_0, dans llama-server sur la 2060.** Le rôle [`llama_server`](../../ansible/roles/llama_server/) est réutilisé sur `lab-studio`, en service permanent (`llama_server_start: true`).
- **Préchauffage par Ansible.** Après `/health`, quand le conteneur vient d’être créé ou démarré, le rôle envoie une phrase avec l’extrait joint : c’est lui qui absorbe les 76 s, pas la première commande vocale.
- **Une intégration Home Assistant maison, [`voix_llama`](../../ansible/roles/home_assistant/files/custom_components/voix_llama/)**, sur le modèle d’`agent_vocal` ([décision 007](007-agent-vocal.md)).
  - Elle lit l’extrait une fois, au chargement, dans `/config/voix_llama/reference.wav`.
  - À chaque phrase, elle l’envoie en WAV brut à `/tts`, avec `lang`, et rend le WAV à Home Assistant.
  - Il n’y a ni passerelle ni limite de taille : l’extrait complet de 17 s est utilisé.
- **La voix : `siwis-reference-01.wav`**, 17 s, l’extrait déjà écouté lors des essais d’empreinte.
- **Ollama est arrêté** (`ollama_start: false`). Son volume et ses modèles sont gardés.
- **Essai à côté de l’existant.** Parakeet sur le port 10301 et une pipeline d’essai dans Home Assistant. Whisper et Piper restent en place jusqu’à la comparaison.

## Compromis acceptés pour l’instant

- **Du code maison** à maintenir quand l’API TTS de Home Assistant change. C’est le même compromis que pour `agent_vocal`. Il a été écrit et importé contre Home Assistant 2026.7.1.
- **Pas de streaming.** La phrase entière est synthétisée avant d’être jouée.
- **L’empreinte est recalculée à chaque phrase.** Son coût est compris dans les 1,7 s mesurées.
- **Le clonage par empreinte seule** ressemble moins à SIWIS qu’un clonage ICL.
- **76 s de silence après une recréation du conteneur hors d’Ansible**, par exemple un `docker compose up` à la main après un changement. Le préchauffage ne couvre que les runs du rôle.
- **Plus d’assistant de repli sur Ollama** quand `lab-forge` ne répond pas.
- **llama-server publie `/tts` sans authentification** sur l’adresse Homelab de `lab-studio`, comme celui de `lab-forge`.

## Conséquences

- Le rôle `llama_server` reçoit `llama_server_warmup` et cite le playbook de la machine dans son message d’échec. Rien ne change sur `lab-forge`.
- Le rôle `home_assistant` reçoit le service `parakeet`, la vérification de son modèle, la copie de l’extrait et l’intégration `voix_llama`.
- Les procédures sont dans [Chaîne audio de lab-studio](../exploitation/chaine-audio.md).
- **Suite :**
  - après la comparaison, Parakeet passe sur le port 10300 et Whisper et Piper sont retirés ;
  - monter `/root/.nv` sur l’hôte supprimerait les 76 s après toute recréation ;
  - Pocket TTS avec SIWIS intégrée reste à écouter ;
  - le nouvel export de Parakeet, et son fp16 pour la 2060, sera à réessayer quand une image de `wyoming-onnx-asr` embarquera un `onnx-asr` qui le lit.

Sources : [doc TTS de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md) · [`/tts` dans le README du serveur](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) · [options de llama.cpp, `common/arg.cpp`](https://github.com/ggml-org/llama.cpp/blob/master/common/arg.cpp) · [wyoming-onnx-asr, fork alceasan](https://github.com/alceasan/wyoming-onnx-asr) · [Parakeet v3 ONNX](https://huggingface.co/istupakov/parakeet-tdt-0.6b-v3-onnx) · [wyoming_openai](https://github.com/roryeckel/wyoming_openai)

**Pour vérifier** — `ansible/host_vars/lab-studio.yml`, `ansible/roles/llama_server/tasks/main.yml`, `ansible/roles/home_assistant/tasks/main.yml`, `ansible/roles/home_assistant/files/custom_components/voix_llama/tts.py`.

[Décisions](index.md) · [Documentation du homelab](../index.md)
