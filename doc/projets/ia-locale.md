---
id: projets.ia-locale
type: explanation
domain: projets
status: proposed
---

# Projet : IA locale

**Statut :** brainstorm du 5 décembre 2026. Seul le moteur de `lab-forge` a fait l’objet d’une décision : la [décision 006](../decisions/006-moteur-llm-de-lab-forge.md). Il est déployé depuis le même jour, avec Qwen4-35B-A3B en UD-IQ4_XS, et l’étape 1 du plan de mesure est faite. Le reste est une piste, à confirmer par des mesures.

Ce document rassemble ce que le matériel du homelab permet en IA locale fin 2026 : quels modèles, sur quelle machine, avec quelle organisation, et où un modèle frontière reste utile. La boucle vocale est traitée dans le [projet assistant vocal](assistant-vocal.md), la répartition des machines dans la [décision 002](../decisions/002-repartition-des-roles.md).

## Ce que le matériel impose

| | `lab-forge` | `lab-studio` |
|---|---|---|
| GPU | RTX 4090, 24 Go, ~1 000 Go/s | RTX 2060, 6 Go, ~336 Go/s, architecture Turing |
| CPU et RAM | Ryzen 9 7900X (AVX-512), DDR5-6000, ~65 à 75 Go/s réels | DDR4, CPU et RAM exacts **à relever** |
| Disponibilité | Peut être éteinte ou en essai | Toujours allumée |

Ce tableau ne garde que ce qui décide des choix ci-dessous. Le matériel complet est dans [Machines](../architecture/machines.md).

- **La vitesse de génération dépend surtout de la bande passante mémoire.** La 4090 lit sa mémoire environ 15 fois plus vite que la DDR5. Un modèle dense qui déborde en RAM devient très lent. Un MoE avec peu de paramètres actifs déborde beaucoup mieux.
- **Le gros CPU est dans la même machine que la 4090.** Y placer la reconnaissance et la synthèse vocales rendrait la voix dépendante de `lab-forge`. Le 7900X et sa DDR5 servent plutôt à recevoir une partie d’un MoE.
- **La 2060 n’a ni bf16 natif ni FlashAttention 2.** llama.cpp, CTranslate2 et ONNX y fonctionnent. Beaucoup de modèles vocaux récents, pensés pour le bf16, peuvent mal se comporter en fp16 : à tester modèle par modèle.

## Organisation envisagée

### `lab-studio` : le front vocal et le mode dégradé

| Fonction | Où | Candidats |
|---|---|---|
| Mot d’activation | Sur le satellite : microWakeWord sur l’ESP32-S3, en place depuis le 16 décembre 2026 (« Okay Nabu ») | – |
| Détection de la fin de parole | CPU | Silero VAD |
| Reconnaissance vocale | CPU | Parakeet v3 en int8, en essai ([décision 009](../decisions/009-chaine-audio-de-la-2060.md)). Pour le streaming : Kyutai STT 1B en_fr |
| Identification du locuteur | CPU | ECAPA-TDNN (SpeechBrain), WeSpeaker |
| Synthèse vocale | 2060 | Qwen3-TTS 1.7B en Q8_0 dans llama.cpp, voix SIWIS, en essai ([décision 009](../decisions/009-chaine-audio-de-la-2060.md)). Pocket TTS sur CPU, Piper en secours |
| Routeur et petit modèle de repli | — | Retirés de la 2060 le 17 décembre 2026. Qwen3-4B-2507 reste dans le volume d’Ollama, arrêté |
| Embeddings du second cerveau | CPU | un modèle multilingue (Qwen3-Embedding 0.6B, bge-m3) |

Depuis le 17 décembre 2026, la 2060 est réservée à la voix ([décision 008](../decisions/008-voix-de-synthese.md)) : Qwen3-TTS y occupe 3,8 Go. La reconnaissance vocale tourne sur le CPU, assez rapide pour Parakeet. Le routeur n’a plus de place prévue : le harness devra en décider.

### La 4090 : trois configurations

Deux moteurs y sont installés, selon la [décision 006](../decisions/006-moteur-llm-de-lab-forge.md) : llama.cpp, le moteur principal réglé finement, et Ollama, le bac à sable pour essayer rapidement un modèle. Ils sont démarrés au besoin, jamais ensemble. Les configurations ci-dessous concernent llama.cpp.

| Configuration | Contenu | Usage |
|---|---|---|
| **Interactif** | Le modèle principal, entièrement en VRAM | Travail, conversation, appels d’outils |
| **Nuit** | Un quant plus précis, avec une partie des experts en RAM | Traitements du second cerveau, sans contrainte de vitesse |
| **Avec Haru** | Haru (~12 Go) plus le MoE, dont les experts débordent en RAM | Conversation en speech-to-speech, avec un modèle à outils chargé à côté |

La configuration avec Haru évite de décharger le modèle à outils à chaque fois que Haru doit rendre la main au harness. C’est possible parce qu’un MoE à ~3B paramètres actifs supporte bien le débordement en RAM.

### Ce qu’il ne faut pas faire passer par le gros modèle

- **Les commandes domotiques simples** : la reconnaissance de phrases locale de Home Assistant d’abord, puis le petit modèle de la 2060. Le gros modèle ne sert que pour les demandes complexes (« prépare la maison pour la nuit »).
- **Le thinking en vocal** : désactivé ou au minimum. Le travail long devient asynchrone : « je m’en occupe », puis une notification à la fin.

## Modèles, en décembre 2026

Sources principales : le classement d’Artificial Analysis et les tailles GGUF publiées. Beaucoup de chiffres viennent des éditeurs, et aucune source ne mesure le français.

### Ce qui tient dans les 24 Go de la 4090

| Modèle | Type | Mémoire | Remarques |
|---|---|---|---|
| **Qwen4-35B-A3B** (4 déc. 2026, Apache 2.0) | MoE, ~3B actifs, 1M de contexte, vision | UD-IQ4_XS ≈ 20,5 Go hors table n-gram | Premier de sa catégorie. Très au-dessus sur l’agentique. **Retenu pour le premier essai** |
| Inkling 2 Mini (Thinking Machines, 20 nov., Apache 2.0) | MoE « bouclé », 26B, ~3B de poids uniques par token | ~15 à 17 Go (estimation) | Ex æquo en tête. Architecture originale : support des moteurs à vérifier |
| Nanbeige4.3-33B | Dense | ~18 à 19 Go (estimation) | Juste derrière. Licence non vérifiée |
| Qwen3.8-27B (août 2026, Apache 2.0) | Dense, attention hybride, vision | Q4_K_M 15,3 Go, 18,7 Go à 32k | Le plus solide en raisonnement pur, outils matures. Solution de repli si Qwen4 pose problème |
| Gemma 4 31B / 26B-A4B (Apache 2.0) | Dense / MoE | 21,6 / 17,9 Go à 32k | Plus bas au classement, à tester pour le français |
| gpt-oss-20b, Mistral Small 3.2, Devstral Small 2 | – | 13 à 19 Go | Appels d’outils fiables (gpt-oss), français natif (Mistral) |

### Plus gros, avec débordement en RAM

Budget réaliste : ~21 Go de VRAM et ~45 à 50 Go de RAM, sans toucher au swap. Les tables n-gram peuvent rester sur le NVMe en `mmap`.

| Modèle | Verdict |
|---|---|
| **Qwen3.8-Flash-Next** (125B-A6B, plus 51B de table n-gram) | Le seul plus gros modèle qui bat nettement Qwen4-35B sur le code difficile. Ne tient qu’en ~3 bits. Licence Qwen Community. **À tester pour la nuit** |
| gpt-oss-120b, Nemotron 3.5 Bolt 74B-A9B, Qwen3.5 122B-A10B | Moins bons que Qwen4-35B au classement. Écartés |
| Ling-3.2-air (124B-A5.5B) | Le meilleur modèle moyen, mais ~70 Go en Q4 et pas encore de GGUF. À surveiller |

Fin 2026, le meilleur modèle de 40 à 150B ne dépasse le meilleur petit que de quelques points. Passer à 128 Go de RAM ne se justifie que si Flash-Next gagne nettement sur les tâches réelles.

### Face aux modèles frontière

Sur l’Intelligence Index d’Artificial Analysis : Qwen4-35B-A3B est à 25, Claude Haiku 5.5 à 37. L’écart se voit surtout sur les tâches agentiques longues, où les erreurs s’accumulent d’une étape à l’autre. Sur les tâches courtes (domotique, résumé, classement, conversation), il est faible.

## Quants et profils

Un seul quant ne convient pas à tous les usages :

| Profil | Quant | Pourquoi |
|---|---|---|
| Interactif | UD-IQ4_XS, tout en VRAM | Vitesse, et 3 à 4 Go de marge pour le cache KV |
| Nuit | Q6_K ou Q8_0, avec le cache d’experts (`--moe-cache-mib`) | Q8_0 est quasi sans perte, et 37,6 Go hors table tiennent dans VRAM + RAM |
| Avec Haru | Un quant K (Q4_K_M, Q4_K_XL), experts en RAM | Les quants IQ sont plus lents dès que le calcul passe par le CPU |

Le test d’Unsloth (300 questions) ne distingue pas IQ3_XXS, IQ4_XS et Q4_K_XL : les écarts sont dans la marge d’erreur. Les mesures du plan ci-dessous trancheront.

## Libérer la VRAM sans arrêter le moteur

Aujourd’hui, llama-server est lancé avec `--model` : un seul processus qui garde son modèle tant qu’il tourne. Le seul moyen de libérer la VRAM est d’arrêter le conteneur (`docker compose -p llama-server stop`, voir [Moteurs de lab-forge](../exploitation/moteurs-de-lab-forge.md)), et l’API ne répond plus jusqu’au prochain démarrage à la main.

Les versions récentes de llama.cpp proposent deux mécanismes, à vérifier dans l’image publiée avant de s’en servir :

```bash
docker run --rm --gpus all <llama_server_image> --help | grep -E 'sleep-idle|models-dir|models-preset|models-max'
```

### Piste 1 : la mise en veille (`--sleep-idle-seconds`)

Après N secondes sans requête, llama-server décharge le modèle et reste joignable. La requête suivante le recharge : quelques dizaines de secondes depuis le NVMe.

- **Mise en place :** une option dans `llama_server_extra_args`, sans changer le rôle.
- **Intérêt :** l’API répond toujours, et la VRAM se libère d’elle-même quand la 4090 ne sert pas. Le harness n’a plus à démarrer le moteur, seulement à accepter une première réponse plus lente.
- **À vérifier :**
  - ce que répondent `/health` et `/metrics` pendant la veille, et si un appel à `/health` réveille le modèle : le rôle et le [playbook de vérification](../../ansible/playbooks/diagnostics/verifier.yml) s’en servent ;
  - le temps de rechargement réel, avec la table n-gram en `mmap` et `--lazy-mode`.
- **Conséquence sur la règle « jamais deux moteurs ensemble » :** un llama-server en veille tourne mais n’occupe plus la VRAM. La vérification compterait alors Ollama démarré à côté comme une erreur. Il faudra décider si la règle porte sur les conteneurs ou sur la VRAM, et adapter le test.

### Piste 2 : le mode routeur

llama-server est lancé sans `--model`, avec un dossier de modèles ou un fichier de préréglages (un par modèle ou par quant, avec ses options). Il charge chaque modèle à la demande, selon le champ `model` de la requête, et l’API permet de piloter la mémoire à la main : `POST /models/load`, `POST /models/unload`, et `GET /models` pour voir ce qui est chargé.

- **Intérêt :** les profils de la 4090 (interactif, nuit, avec Haru) deviennent des préréglages. On bascule par l’API, sans modifier `host_vars` ni relancer Ansible. Le service de gestion de la VRAM prévu pour Haru n’aurait qu’à appeler `unload` avant de charger Haru, puis `load` après.
- **Mise en place :** une évolution du rôle `llama_server`. Le [catalogue des modèles](../../ansible/host_vars/lab-forge/modeles.yml), en place depuis le 25 décembre 2026, contient déjà les réglages de chaque modèle : Ansible en générerait le fichier de préréglages. Le contrôle par fichier témoin reste valable, fichier par fichier.
- **À vérifier :**
  - le nombre de modèles chargés en même temps (`--models-max`), à garder à 1 sur une carte de 24 Go ;
  - la combinaison avec la mise en veille ;
  - ce que devient `/health` en mode routeur.
- **Concurrent :** llama-swap fait la même chose devant plusieurs processus llama-server, avec un fichier de configuration à lui. Le mode routeur évite un composant de plus, si ses possibilités suffisent.

### Ordre envisagé

1. Activer la mise en veille dès que l’option est confirmée dans l’image : elle règle le besoin immédiat, celui de ne pas laisser le modèle chargé pour rien.
2. Passer au mode routeur quand un deuxième profil sera réellement utilisé, au plus tard pour l’étape « nuit » du plan de mesure ou pour la coexistence avec Haru.

## Plan de mesure

1. **Démarrage** avec MTP, pour valider l’ensemble : couches sur le GPU, table sur le CPU, VRAM dans Grafana, `/health`.
2. **Vitesse de base sans MTP**, puis avec MTP, en thinking (`temp 1.0`) et sans (`temp 0.7`). Le gain de MTP baisse quand la température monte. La première requête après un démarrage sert de chauffe et ne compte pas.
3. **Divergence KL** de IQ3_XXS, IQ4_XS, Q4_K_XL et Q6_K par rapport à Q8_0, sur un corpus de texte français sans données personnelles (`llama-perplexity --kl-divergence`).
4. **Appels d’outils réels** : 20 à 30 appels (Home Assistant, opérations sur le vault), en comptant les JSON invalides.
5. **Contexte** : passer de 32k à 64k, puis à 128k, et relever la VRAM à contexte plein. Le code est à 128k depuis le 6 décembre 2026 (config C), sans mesure à 64k (config B vide). Ne pas quantifier le cache KV avant d’avoir vérifié que llama.cpp le gère sur les couches à attention linéaire.
6. **Nuit** : Qwen4-35B en Q8_0 contre Flash-Next en ~3 bits, sur 20 à 30 tâches de second cerveau, avec et sans passe de vérification.

### Premières mesures

Les valeurs relevées sont dans le [comparatif des configurations](../benchmark/comparatif.md) : config A pour le premier démarrage du 5 décembre 2026, config C pour le contexte de 128k.

Ce qu’on en tire pour la suite :

- **La vitesse dépasse largement le besoin interactif.** Reste à mesurer la part de MTP : même série de questions avec `mtp: false` dans le catalogue (étape 2).
- **La marge de VRAM est d’environ 3,4 Go** à 11k tokens. Le passage à 64k (étape 5) semblait possible. Le contexte est passé depuis à 128k : la VRAM reste à mesurer à contexte plein, pas à 11k.
- **La qualité de mise en forme est une impression, pas une mesure.** Les étapes 3 et 4 (divergence KL, appels d’outils) restent nécessaires avant d’en faire le modèle des tâches du harness.

## Modèle frontière : Claude Code comme exécuteur de tâches

En attendant que le local suffise pour le travail agentique long, le harness peut confier une tâche à Claude Code en mode non interactif (`claude -p`), comme si la demande était tapée dans un terminal.

- **Claude Code est une destination de plus, pas un moteur `/v1`.** Le harness lui délègue une tâche entière, et la décision 002 reste valable pour les modèles locaux.
- **Une frontière de confidentialité imposée par l’architecture :**
  - un compte Unix dédié, **hors du groupe `docker`** (sur `lab-studio`, ce groupe équivaut à root), sans sudo ;
  - un dossier de travail dédié, sans le second cerveau ni le mot de passe Vault ;
  - seulement les outils marqués `cloud-ok`, passés par `--mcp-config`, et des outils restreints par `--allowedTools` ;
  - un journal de ce qui part vers le cloud.
- **La route est réservée à l’utilisateur principal**, grâce à l’identification du locuteur : le compte Claude est personnel.
- **Les quotas de l’abonnement** : si la limite est atteinte, le harness se rabat sur le local.
- **Intégration** : sortie en `stream-json`, reprise de session (`--resume`), une tâche à la fois avec une durée maximale et `--max-turns`. Le jeton d’authentification va dans Vault. Vérifier les options avec `claude --help`.
- **Le modèle frontière comme professeur** : il aide à construire le jeu d’évaluation et à juger les réponses des modèles locaux, pour basculer chaque route vers le local dès qu’il atteint le niveau voulu.

| Route | Aujourd’hui | Bascule vers le local |
|---|---|---|
| Domotique | Local | Déjà fait |
| Conversation vocale | Local | Déjà fait |
| Second cerveau | Local obligatoire (données personnelles) | Imposé |
| Travail sur des données `cloud-ok` | Claude Code | Quand le local réussit le jeu d’évaluation |
| Agentique longue sur le homelab | Claude Code | Probablement 2027 ou plus tard |

## Second cerveau : un pipeline de nuit plutôt qu’un agent autonome

Un agent qui réécrit seul le vault accumule des erreurs silencieuses, quel que soit le modèle. Le principe retenu :

- **Un pipeline piloté par le code** : le harness enchaîne des étapes courtes (lire, trouver les liens, proposer, vérifier), et le modèle n’en exécute qu’une à la fois.
- **Des opérations atomiques** : tags, frontmatter, liens, résumé dans une section dédiée, notes de synthèse dans un dossier à part. Les textes écrits à la main ne sont jamais réécrits.
- **Git comme filet de sécurité** : l’agent travaille sur une branche `agent/nuit-AAAA-MM-JJ`, et une note « Rapport de la nuit » liste ses propositions, à fusionner ou à jeter. Les opérations qui ont fait leurs preuves pourront être fusionnées automatiquement.
- **Le temps de calcul comme levier** : effort `xhigh`, passe de vérification, plusieurs propositions pour les décisions sensibles. Une nuit à ~40 tok/s représente environ 1,1 million de tokens.
- **L’auto-amélioration reste sous contrôle** : l’agent peut proposer de modifier ses instructions, mais la modification passe par le jeu d’évaluation et une validation manuelle.

## Questions ouvertes

- Le CPU et la RAM de `lab-studio`, qui décident où va la synthèse vocale.
- Le niveau en français de Qwen4-35B-A3B et de ses concurrents.
- La gestion des profils de la 4090 : mode routeur de llama-server, llama-swap, service maison de gestion de la VRAM, ou une combinaison (voir [Libérer la VRAM sans arrêter le moteur](#libérer-la-vram-sans-arrêter-le-moteur)).
- `lab-forge` allumée en permanence ou réveillée à la demande (Wake-on-LAN de la RTL8125).
- Les étiquettes de sensibilité des outils MCP du harness.

## Sources

- [Artificial Analysis — modèles ouverts de 4 à 40B](https://artificialanalysis.ai/models/open-source/small) et [de 40 à 150B](https://artificialanalysis.ai/models/open-source/medium)
- [Tailles GGUF réelles de 35 modèles (octobre 2026)](https://dev.to/gpunz/how-much-vram-do-open-llms-really-need-real-gguf-sizes-for-35-models-october-2026-28n2)
- Qwen4-35B-A3B : [enjoy.dev](https://enjoy.dev/blog/qwen4-35b-a3b/), [ai-tldr](https://ai-tldr.dev/models/qwen4-35b-a3b/), [exécution sur 24 Go](https://pasqualepillitteri.it/en/news/39001/qwen4-35b-a3b-run-locally-24gb)
- [Inkling 2 Mini — Artificial Analysis](https://artificialanalysis.ai/articles/inkling-2-mini)
- Qwen3.8-Flash-Next : [README officiel](https://raw.githubusercontent.com/QwenLM/Qwen3.8-Flash-Next/main/README.md), [Unsloth](https://unsloth.ai/docs/models/qwen3.8-next)
- [Débordement des MoE dans llama.cpp : `--n-cpu-moe` et cache d’experts](https://www.developersdigest.tech/blog/llama-cpp-moe-offload-n-cpu-moe-vs-moe-cache-2026)
- [Kyutai STT](https://kyutai.org/stt/) et [modèles TTS open source en 2026](https://www.cekura.ai/blogs/open-source-tts)

[Projets](index.md) · [Documentation du homelab](../index.md)
