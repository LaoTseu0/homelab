---
id: decisions.008-voix-de-synthese
type: decision
domain: decisions
status: accepted
---

# 008 — Donner à l’assistant la voix SIWIS

**Statut :** expérimental. Décidé le 17 décembre 2026 ; extrait `siwis-reference-01` retenu, mise en œuvre par la [décision 009](009-chaine-audio-de-la-2060.md).
**Date :** décembre 2026.

## Contexte

- La synthèse vocale actuelle est Piper `fr_FR-siwis-medium`, sur le CPU de `lab-studio` ([Services](../architecture/services.md)). La reconnaissance est Whisper `small-int8`, sur CPU elle aussi. La RTX 2060 (6 Go) ne sert à aucun maillon de la voix.
- L’administrateur réserve désormais la 2060 à la chaîne audio : reconnaissance et synthèse vocales.
- Les synthèses récentes clonent une voix à partir d’un court extrait. La voix doit rester la même partout, synthèse classique comme speech-to-speech plus tard ([projet assistant vocal](../projets/assistant-vocal.md#points-de-vigilance)).
- L’administrateur ne veut pas utiliser sa propre voix.

## Recherche du 17 décembre 2026

### Moteurs de synthèse en français

Aucun comparatif indépendant de la qualité en français n’a été trouvé. Le classement vient des éditeurs et de comparatifs généraux.

| Modèle | Taille | Matériel | Licence | Remarques |
|---|---|---|---|---|
| Piper `fr_FR-siwis-medium` | 60 Mo | CPU | MIT | en place, le plancher |
| Pocket TTS (Kyutai) | 100M | CPU | CC BY 4.0 | clonage, environ 6 fois le temps réel sur CPU |
| Phonon 40M FR (Gradium) | 40M | CPU | CC BY-NC 4.0, accès à demander | entraîné sur le seul français, construit sur Pocket TTS |
| Qwen3-TTS 0.6B | 0.6B | GPU | Apache 2.0 | clonage en 3 secondes |
| **Qwen3-TTS 1.7B** | 1.7B | GPU | Apache 2.0 | GGUF officiel de ggml-org pour llama.cpp ; le meilleur candidat ouvert cité pour le français |
| Chatterbox Multilingual V3 | ~0.5B | GPU | MIT | plus développé par Resemble AI ; taux d’erreur élevés signalés |
| VoxCPM2 | 2B | GPU, ~8 Go | Apache 2.0 | trop gros pour la 2060 |

### Où les faire tourner

- **llama.cpp sait faire de la synthèse vocale depuis l’automne 2026** : `llama-tts`, et `llama-server` avec `/tts` et `/v1/audio/speech`. Qwen3-TTS, Pocket TTS et une quinzaine d’autres modèles y tournent ; la plupart doivent d’abord être convertis en GGUF.
- **Sa reconnaissance vocale ne prend que des modèles audio-LLM** (Qwen3-ASR, Voxtral) par `/v1/audio/transcriptions` et `/v1/realtime`. Parakeet, Canary et Kyutai STT n’y tournent pas : ils demandent ONNX Runtime (wyoming-onnx-asr) ou `moshi-server`.
- **llama-server parle l’API OpenAI, Home Assistant parle Wyoming.** Les relier demande une passerelle comme [wyoming_openai](https://github.com/roryeckel/wyoming_openai), ou le futur front vocal du harness.

### Place sur la 2060

| Composant | VRAM estimée |
|---|---|
| Parakeet v3, ONNX fp16 | ~2 Go |
| Qwen3-TTS 1.7B, GGUF Q8_0 et son mmproj Q8_0 (1,85 + 0,45 Go) | ~2,8 Go |
| **Total** | **~4,8 Go sur 6** |

Qwen3-TTS 1.7B en PyTorch fp16 (~4,5 à 5 Go) ne tiendrait pas à côté de Parakeet, et la 2060 n’a pas de bf16 natif. En GGUF dans llama.cpp, ces deux problèmes disparaissent. Les estimations sont à mesurer avec `nvidia-smi`. Le routeur Qwen3-4B d’Ollama, prévu sur la 2060 par le [projet IA locale](../projets/ia-locale.md), n’y tient plus.

## Options examinées pour la voix

- **La voix de l’administrateur** : écartée par l’administrateur.
- **SIWIS French Speech Synthesis Database** : une voix féminine française professionnelle, enregistrée en studio pour la synthèse vocale, sous licence CC BY 4.0, avec la transcription exacte de chaque phrase. C’est la voix de l’actuel Piper `fr_FR-siwis-medium`. Une version 24 kHz, le format de sortie de Qwen3-TTS, est publiée sur Hugging Face ([Rcarvalo/siwis-fr-24k](https://huggingface.co/datasets/Rcarvalo/siwis-fr-24k)).
- **Une voix 100 % synthétique, créée par Qwen3-TTS VoiceDesign** à partir d’une description écrite (« voix masculine grave, calme… ») : personne de réel derrière et timbre au choix, mais il faut faire tourner ce modèle en PyTorch, idéalement sur la 4090.
- **Les 9 voix prédéfinies de Qwen3-TTS CustomVoice** : elles parlent toutes français, mais c’est un autre modèle que Base, publié en GGUF par la communauté seulement.

## Choix et motif

- **La voix SIWIS, décidée le 17 décembre 2026 par l’administrateur.** Licence claire, voix faite pour la synthèse, transcriptions exactes, et continuité avec la voix de Piper.
- **La référence est un extrait de 15 à 20 secondes** : Qwen3-TTS accepte 30 secondes au plus, et la doc de llama.cpp recommande toujours une voix de référence. Les phrases de SIWIS durent 4 secondes en moyenne : le script [extraire-reference-siwis.py](../../scripts/voix/extraire-reference-siwis.py) assemble des phrases consécutives d’une même session, séparées de 0,35 seconde de silence, et écrit chaque candidat en WAV 24 kHz mono avec sa transcription.
- **Le moteur visé pour les essais est Qwen3-TTS 1.7B en GGUF** dans llama-server sur la 2060, à côté de Parakeet v3. Ce n’est pas encore un choix : il reste à l’écouter et à le comparer à Pocket TTS.

## Compromis acceptés pour l’instant

- **Une voix déjà entendue.** SIWIS est une base publique utilisée par d’autres projets, dont Piper.
- **Une seule voix, féminine.** VoiceDesign reste possible plus tard pour une autre voix.
- **Des phrases de discours parlementaires.** Les phrases neutres du premier fichier sont des débats de l’Assemblée nationale : le ton est posé, mais les thèmes sont politiques. Une autre partie de la base (`--phrase-min`, autre fichier parquet) peut donner un autre extrait.
- **Attribution obligatoire.** CC BY 4.0 impose de citer la source ; le script écrit `ATTRIBUTION.txt` à côté des extraits.

## Mise en œuvre

Sur `lab-forge`, le 17 décembre 2026 :

| Élément | Emplacement |
|---|---|
| Qwen3-TTS 1.7B Base, GGUF bf16 et Q8_0 avec leurs mmproj, commit `ca27d74b` | `/srv/models/voix/ggml-org/Qwen3-TTS-12Hz-1.7B-Base-GGUF/` |
| SIWIS 24 kHz, premier des 5 fichiers parquet (2 000 phrases), commit `c77b462e` | `/srv/models/voix/references/siwis-fr-24k/data/` |
| Cinq candidats extraits, de 16 à 19 secondes | `/srv/models/voix/references/siwis-fr-24k/extraits/` |

Commande d’extraction, sur `lab-forge` (pipx installe pyarrow, soundfile et numpy dans un environnement temporaire) :

```bash
pipx run extraire-reference-siwis.py /srv/models/voix/references/siwis-fr-24k/data/train-00000-of-00005.parquet --sortie /srv/models/voix/references/siwis-fr-24k/extraits
```

Restent à faire : écouter les candidats et en garder un, copier le modèle et la référence sur `lab-studio`, puis mesurer la qualité et la VRAM.

### Amendement du 17 décembre 2026 : clonage par empreinte

Les essais sur la 2060 ont changé deux points de cette fiche. La suite est dans la [décision 009](009-chaine-audio-de-la-2060.md).

- **Pas de mode ICL avec ce mmproj.** Le mmproj Q8_0 de ggml-org ne contient pas l’encodeur du tokenizer audio. La transcription de l’extrait ne sert donc pas : le clonage passe par l’empreinte vocale seule, calculée à partir de l’extrait.
- **L’extrait accompagne chaque requête.** llama-server n’a pas d’option pour fixer une voix au démarrage, et Qwen3-TTS Base n’a aucune voix prédéfinie.
- **Extrait retenu : `siwis-reference-01.wav`**, 17 s, envoyé en entier.
- **VRAM mesurée : 3,8 Go** pour llama-server avec le Q8_0 et son mmproj, au lieu des 2,8 Go estimés plus haut. Parakeet tourne sur le CPU et ne prend pas de VRAM.

Sources : [doc TTS de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal/tts.md) · [README du serveur llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) · [Qwen3-TTS 1.7B GGUF](https://huggingface.co/ggml-org/Qwen3-TTS-12Hz-1.7B-Base-GGUF) · [SIWIS 24 kHz](https://huggingface.co/datasets/Rcarvalo/siwis-fr-24k) · [base SIWIS d’origine](https://datashare.ed.ac.uk/handle/10283/2353) · [TTS français pour agent vocal, micdrop](https://micdrop.dev/blog/french-text-to-speech-voice-agent) · [comparatif TTS français, gouthiere.be](https://benoit.gouthiere.be/guides/gpu-cloud-ia/audio-ia-gpu-cloud/tts-open-source-comparatif/) · [Phonon, Gradium](https://gradium.ai/blog/release-phonon-open-weight) · [Pocket TTS, Kyutai](https://github.com/kyutai-labs/pocket-tts)

**Pour vérifier** — `scripts/voix/extraire-reference-siwis.py` ; sur `lab-forge`, `/srv/models/voix/references/siwis-fr-24k/extraits/candidats.tsv`.

[Décisions](index.md) · [Documentation du homelab](../index.md)
