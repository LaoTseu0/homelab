---
id: decisions.006-moteur-llm-de-lab-forge
type: decision
domain: decisions
status: accepted
---

# 006 — Servir les modèles de `lab-forge` avec llama.cpp

**Statut :** expérimental. Déployé le 5 décembre 2026 ; premières mesures dans le [comparatif des configurations](../benchmark/comparatif.md). Le modèle sera réévalué au terme du plan de mesure.
**Date :** décembre 2026.

## Contexte

- D’après la [décision 002](002-repartition-des-roles.md), `lab-forge` fait le calcul sans état. Ollama y est déployé, sans aucun modèle (`ollama_models: []`).
- La RTX 4090 doit servir plusieurs usages : réponses interactives, traitements de nuit, et plus tard coexistence avec un modèle vocal comme Haru. Chacun demande un réglage fin : choix exact de la quantification, placement de chaque groupe de poids entre GPU et RAM, cache d’experts, décodage spéculatif. Le contexte complet est dans le [projet IA locale](../projets/ia-locale.md).
- Le premier modèle visé, Qwen4-35B-A3B, est sorti le 4 décembre 2026. Il porte une table d’embeddings n-gram d’environ 11 Go (en 4 bits) qu’il faut laisser hors de la VRAM. llama.cpp le prend en charge depuis le build b12969 du 3 décembre. Le tag par défaut d’Ollama ne tient pas dans 24 Go.
- Le seul accès Internet du Homelab passe par le Wi-Fi du Pi 4. Télécharger un GGUF de 30 à 60 Go prend longtemps et sature cet accès pendant tout le transfert.

## Options examinées

- **Ollama comme seul moteur de `lab-forge`** : impossible de placer la table n-gram ni les experts, pas de cache d’experts ni de MTP, et le tag par défaut ne tient pas dans 24 Go. Le modèle n’est pas non plus fixé par une révision précise.
- **Retirer Ollama de `lab-forge`** : on perdrait l’essai rapide d’un modèle de sa bibliothèque, alors qu’Ollama arrêté ne coûte rien.
- **Les deux moteurs démarrés en permanence** : un modèle chargé par Ollama empêche llama-server de démarrer avec toutes ses couches sur le GPU, et un llama-server qui occupe la carte fait déborder Ollama sur le CPU, sans erreur visible.
- **vLLM ou SGLang** : ils sont utiles pour servir beaucoup de requêtes en parallèle, mais le modèle doit tenir entièrement en VRAM, sans répartition fine avec la RAM. Avec un seul utilisateur, ce gain ne sert pas. À revoir si le harness lance des sous-agents en parallèle.
- **Télécharger avec `-hf` au démarrage du conteneur** : le fichier n’est pas fixé par un commit, un republish d’Unsloth change le modèle sans prévenir, et le démarrage dépend de Hugging Face. Le projecteur vision peut aussi être chargé et prendre de la VRAM pour rien.
- **Télécharger pendant un run ordinaire avec `get_url` et sa somme de contrôle** : le premier run et chaque changement de modèle bloquent le déploiement et saturent la passerelle. De plus, `get_url` recalcule la somme du fichier existant à chaque run, soit 30 à 60 Go relus.
- **Un miroir des modèles sur le NAS** : il éviterait de repasser par la passerelle après une réinstallation de `lab-forge`, mais les essais des prochaines semaines rempliraient le NVMe de 1 To. À reconsidérer avec un NVMe plus grand.
- **Une image sur un tag flottant** (`server-cuda`) : le build changerait à chaque redéploiement, alors que le support de Qwen4 exige un build précis.

## Choix et motif

- **llama.cpp (`llama-server`) devient le moteur principal de `lab-forge`.** Ollama y reste comme bac à sable, pour essayer en quelques minutes un modèle de sa bibliothèque avant de décider s’il mérite un déploiement sous llama.cpp. Les deux exposent l’API de la décision 002, `/v1/chat/completions` compatible OpenAI : un client ne change que l’adresse et le nom du modèle. Sur `lab-studio`, Ollama reste le moteur de la RTX 2060, toujours démarré.
- **Sur `lab-forge`, les moteurs sont installés mais ne tournent pas en permanence.** Ansible dépose les fichiers Compose et télécharge les images, sans démarrer les services. Un service déjà démarré est recréé pour appliquer sa nouvelle configuration. Le moteur nécessaire est démarré au besoin, **jamais les deux en même temps** : à la main pour l’instant, puis par le service de gestion de la VRAM prévu pour Haru.
- **Un rôle `llama_server`, construit sur le modèle du rôle `ollama` :**
  - un projet Compose ;
  - l’image `server-cuda` de ggml-org, publiée sous `studio/llama-cpp:<tag>` et fixée par digest ; son numéro de build est relevé avec `llama-server --version` ;
  - l’API et `/metrics` publiés sur l’adresse Homelab de la machine (`llama_server_listen_ip`), jamais sur `0.0.0.0` ;
  - l’attente de `/health` en fin de rôle, quand le service tourne. Une option inconnue du build ou un modèle qui ne se charge pas fait échouer le run, au lieu d’un conteneur qui redémarre en boucle sans qu’on le voie.
- **Le modèle est un fichier déclaré et vérifié.** Chaque GGUF est déclaré dans `host_vars` par son dépôt Hugging Face, son commit, son nom de fichier et sa somme SHA-256. Il est stocké dans `/srv/models/llama`, monté en lecture seule et chargé avec `-m`. L’option `-hf` n’est pas utilisée.
- **Un run ordinaire ne télécharge jamais de modèle.**
  - Après un téléchargement vérifié, le rôle écrit un fichier témoin `<fichier>.sha256` à côté du modèle.
  - Un run ordinaire compare ce témoin à la variable, sans relire le modèle. S’il manque ou diffère, le run échoue et indique la commande à lancer.
  - Le téléchargement est une action explicite : il ne s’exécute qu’avec `-e llama_server_download=true`. Des tags `[never, modeles]` ne suffiraient pas : les tâches d’un rôle héritent de son tag `llama_server`, et `--tags llama_server` lancerait aussi le téléchargement.
- **Premier essai : Qwen4-35B-A3B, quant `UD-IQ4_XS` d’Unsloth :**
  - le modèle entier en VRAM, sauf la table n-gram, laissée sur le CPU (`-ot per_layer_token_embd=CPU`, avec `--load-mode mmap --lazy-mode on`) ;
  - contexte de 32 768 tokens, une seule requête à la fois (`--parallel 1`) ;
  - échantillonnage par défaut recommandé par Qwen pour le mode thinking : `temp 1.0`, `top-p 0.95`, `top-k 20`, `min-p 0.0`. Le `min-p` est explicite, car llama.cpp utilise 0.05 par défaut. Les clients envoient leurs propres réglages en mode non-thinking ;
  - décodage spéculatif par la couche MTP du modèle, piloté par la variable `llama_server_mtp`. Activé au premier démarrage pour valider l’ensemble, puis désactivé pour mesurer la vitesse de base.
- **Une variable `llama_server_extra_args`** permet d’essayer des options depuis `host_vars`, sans modifier le modèle Compose.

## Compromis acceptés pour l’instant

- **Aucune authentification** sur l’API, comme pour Ollama (décisions [002](002-repartition-des-roles.md) et [005](005-wifi-du-homelab.md)). Tout le réseau Homelab peut l’appeler, et l’interface web intégrée à llama-server aussi.
- **Un seul modèle chargé à la fois.** Changer de quant ou de modèle passe par les variables, puis par un run de téléchargement et un run ordinaire. *Note du 25 décembre 2026 : les modèles sont maintenant décrits dans un catalogue, et `llama_server_modele` choisit celui qui est utilisé. Le téléchargement et le changement se font dans le même run.* Les profils (nuit, coexistence avec Haru) et leur bascule automatique viendront plus tard, avec le service de gestion de la VRAM ou llama-swap.
- **L’exclusivité des moteurs est une règle manuelle** tant que le service de gestion de la VRAM n’existe pas : arrêter un moteur avant d’en démarrer un autre.
- **Un moteur arrêté ne répond pas.** Le futur harness devra le démarrer, ou se rabattre sur la 2060. Sa cible Prometheus apparaît `down`, comme quand `lab-forge` est éteinte : ce n’est pas une panne.
- **Après une réinstallation de `lab-forge`, les modèles repassent par la passerelle**, puisqu’il n’y a pas de miroir.
- **Le modèle a quelques jours.** Les quants et le support de llama.cpp vont encore changer. Le commit et le digest figés protègent des changements involontaires, mais chaque mise à jour reste une décision manuelle.
- **Les options `--load-mode`, `--lazy-mode` et `--spec-type draft-mtp` sont très récentes.** Un build trop ancien refuse de démarrer. L’attente de `/health` le détecte, et `llama-server --help` dans l’image figée le confirme avant de déployer.

## Conséquences

- Le playbook de `lab-forge` reçoit le rôle `llama_server` après `registry_client`, et garde le rôle `ollama`.
- Le rôle `ollama` reçoit une variable qui décide s’il démarre le service : vraie par défaut, pour `lab-studio`, et fausse sur `lab-forge`. Le conteneur Ollama qui tourne aujourd’hui sur `lab-forge` est arrêté une fois à la main.
- La bascule d’un moteur à l’autre se fait à la main, en arrêtant le moteur actif avant de démarrer l’autre : [Basculer d’un moteur à l’autre](../exploitation/moteurs-de-lab-forge.md#basculer-dun-moteur-à-lautre).
- Prometheus reçoit une cible `/metrics` (job `llm`) par machine qui déclare `llama_server_image`, comme le playbook, qui saute le rôle tant que l’image n’est pas publiée. Le [playbook de vérification](../../ansible/playbooks/diagnostics/verifier.yml) contrôle `/health` des moteurs démarrés, signale les moteurs arrêtés sans les compter comme une panne, et échoue si Ollama et llama-server tournent ensemble sur une machine.
- Au déploiement, [Services](../architecture/services.md), [Réseau](../architecture/reseau.md) (port 8080) et [Parcours des requêtes](../architecture/parcours-des-requetes.md) sont mis à jour.
- Changer de modèle passe par les variables, un run de téléchargement explicite, puis un run ordinaire : [Changer de modèle ou de quant](../exploitation/moteurs-de-lab-forge.md#changer-de-modèle-ou-de-quant).
- Le rôle `ollama` télécharge encore ses modèles pendant le run (`ollama pull`). C’est acceptable pour les petits modèles de `lab-studio`, mais la même règle pourra lui être appliquée.

**Pour vérifier** — `ansible/roles/llama_server/tasks/main.yml`, `ansible/host_vars/lab-forge/main.yml`, `ansible/host_vars/lab-forge/modeles.yml`.

[Décisions](index.md) · [Documentation du homelab](../index.md)
