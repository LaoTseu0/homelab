---
id: architecture.volumes
type: reference
domain: architecture
status: current
---

# Volumes

Chaque machine a son propre `/srv` : c’est l’emplacement prévu par Linux pour les données des services de la machine. Les `/srv` du NAS, de `lab-studio` et de `lab-forge` sont donc trois dossiers distincts, sur trois disques différents. Le matériel de stockage est décrit dans [Machines](machines.md).

| Machine | `/srv` |
|---|---|
| NAS | Le NVMe de données, monté par Ansible. Le système reste sur la microSD |
| `lab-forge` | Le volume LVM `ubuntu-vg/data` de 3 Tio, monté par Ansible. La racine garde son volume de 100 Gio |
| `lab-studio` | Un dossier de la racine, sans disque dédié |

## Le montage de `/srv` par data_disk

Sur le NAS et sur `lab-forge`, le [rôle data_disk](../../ansible/roles/data_disk/tasks/main.yml) monte le disque de données et inscrit le montage dans `/etc/fstab` :

| Réglage | Valeur | Raison |
|---|---|---|
| Source | `UUID=<data_disk_uuid>` | L’UUID identifie le système de fichiers lui-même. Un nom comme `/dev/nvme0n1p1` peut changer selon l’ordre de détection des disques |
| Point de montage | `/srv` | |
| Système de fichiers | `ext4` | Système de fichiers existant sur le disque, Ansible ne le formate pas |
| Options | `defaults,nofail` | `nofail` laisse la machine démarrer si le disque manque, pour garder l’accès SSH et réparer |

L’UUID attendu est déclaré dans les variables de chaque machine (`data_disk_uuid`) : [NAS](../../ansible/host_vars/nas/main.yml), [lab-forge](../../ansible/host_vars/lab-forge/main.yml).

### Protection des services

Avec `nofail`, la machine peut démarrer sans son disque de données. `/srv` serait alors un dossier vide de la racine, et un service qui y écrirait remplirait la microSD ou le volume système au lieu du disque de données. Pour l’éviter, chaque service listé dans `data_disk_dependent_services` reçoit un complément systemd `data-disk.conf` ([modèle](../../ansible/roles/data_disk/templates/data-disk.conf.j2)) :

| Directive | Effet |
|---|---|
| `RequiresMountsFor=/srv` | Le service attend le montage de `/srv` avant de démarrer |
| `AssertPathIsMountPoint=/srv` | Le service refuse de démarrer si `/srv` n’est pas un point de montage |
| `ExecStartPre=findmnt … --source UUID=…` | Le service refuse de démarrer si le disque monté n’est pas celui attendu |

Services protégés : Samba, containerd et Docker sur le NAS ; containerd et Docker sur `lab-forge`.

Sur ces deux machines, Docker et containerd stockent leurs propres données sur `/srv` : `data-root` vaut `/srv/docker` et `root` vaut `/srv/containerd` ([rôle Docker](../../ansible/roles/docker/tasks/main.yml)). Les volumes Docker et les logs des conteneurs y sont donc aussi. Sur toutes les machines Docker, `lab-studio` compris, le rôle fait tourner les logs : 3 fichiers de 10 Mo au plus par conteneur (`docker_log_max_size`, `docker_log_max_file`). Un conteneur créé avant ce réglage garde des logs sans limite jusqu’à sa recréation.

### Vérifier le montage

Sur la machine :

```bash
findmnt --mountpoint /srv
```

Pour le NAS, depuis le dossier `ansible/` sous WSL, le playbook [`lire-nas.yml`](../../ansible/playbooks/diagnostics/lire-nas.yml) compare l’UUID monté à celui des variables :

```bash
ansible-playbook playbooks/diagnostics/lire-nas.yml --ask-vault-pass
```

## NAS

Toutes les données du NAS sont sur le NVMe monté sur `/srv`.

| Chemin | Contenu | Propriétaire et droits | Géré par |
|---|---|---|---|
| `/srv/partages` | Dossier parent des partages Samba | `root`, `0755` | [rôle samba](../../ansible/roles/samba/tasks/main.yml) |
| `/srv/partages/<dossier>` | Espace personnel d’un compte, un par entrée de `samba_users` | le compte, `0700` | rôle samba |
| `/srv/samba` | Base des comptes Samba (`passdb`) et état du service | Samba | [`smb.conf`](../../ansible/roles/samba/templates/smb.conf.j2) |
| `/srv/git` | Dépôts Git bare listés dans `git_server_repositories` | `pinas:agents`, `2750` | [rôle git_server](../../ansible/roles/git_server/tasks/main.yml) |
| `/srv/registry` | Projet Compose du registry (`compose.yml`) | `root`, `0755` | [rôle registry](../../ansible/roles/registry/tasks/main.yml) |
| `/srv/registry/auth` | Comptes de publication (`htpasswd`) | `root`, `0700` | rôle registry |
| `/srv/registry/reader-auth` | Comptes de téléchargement (`htpasswd`) | `root`, `0700` | rôle registry |
| `/srv/registry/tls` | Clé privée et certificat HTTPS | `root`, `0700` | rôle registry |
| `/srv/registry/registry.crt` | Copie publique du certificat, lue par les clients | `root`, `0644` | rôle registry |
| `/srv/appdata/registry` | Images publiées | `root`, `0755` | rôle registry |
| `/srv/compose/prometheus` | Projet Compose `prometheus` : `compose.yml` et ses sauvegardes | `root`, `0755` | [rôle prometheus](../../ansible/roles/prometheus/tasks/main.yml) |
| `/srv/prometheus` | `prometheus.yml` généré depuis l’inventaire, et ses sauvegardes. Monté en lecture seule sur `/etc/prometheus` | `root`, `0755` | rôle prometheus |
| `/srv/appdata/prometheus` | Base de séries temporelles, montée sur `/prometheus`. Rétention de 90 jours (`prometheus_retention_time`), 20 Go au plus (`prometheus_retention_size`) | `nobody` (65534), `0755` | rôle prometheus |
| `/srv/compose/grafana` | Projet Compose `grafana` : `compose.yml` et ses sauvegardes | `root`, `0755` | [rôle grafana](../../ansible/roles/grafana/tasks/main.yml) |
| `/srv/grafana/provisioning` | Source de données Prometheus et fournisseur de tableaux de bord. Monté en lecture seule | `root`, `0755` | rôle grafana |
| `/srv/grafana/dashboards` | Tableaux de bord JSON copiés du dépôt. Monté en lecture seule | `root`, `0755` | rôle grafana |
| `/srv/grafana/plugins` | Plugins de `grafana_plugins`, décompressés. Monté en lecture seule | `root`, `0755` | rôle grafana |
| `/srv/grafana/admin_password` | Mot de passe du compte `admin`, tiré de Vault, monté comme secret Compose | `472`, `0400` | rôle grafana |
| `/srv/appdata/grafana` | Base SQLite de Grafana : utilisateurs, préférences, sessions | `472:root`, `0750` | rôle grafana |
| `/srv/docker` | Données du moteur Docker | `root`, `0710` | [rôle Docker](../../ansible/roles/docker/tasks/main.yml) |
| `/srv/containerd` | Données de containerd | `root`, `0700` | rôle Docker |

Le compte 472 est celui sous lequel l’image officielle exécute Grafana, et `nobody` celui de Prometheus. La remise en service du NAS et l’état des sauvegardes sont décrits dans [Exploitation](../exploitation/remettre-le-nas-en-service.md).

## lab-forge

`/srv` est le volume logique `ubuntu-vg/data` (3 Tio, ext4) du NVMe de 4 To de la tour. La racine est sur `ubuntu-vg/ubuntu-lv` (100 Gio).

| Chemin | Contenu | Propriétaire et droits | Géré par |
|---|---|---|---|
| `/srv/docker` | Données du moteur Docker, dont le volume `ollama` : les modèles d’Ollama, montés sur `/root/.ollama` | `root`, `0710` | [rôle Docker](../../ansible/roles/docker/tasks/main.yml), volume créé par le [rôle ollama](../../ansible/roles/ollama/tasks/main.yml) |
| `/srv/containerd` | Données de containerd, dont les images | `root`, `0700` | rôle Docker |
| `/srv/compose/ollama` | Projet Compose `ollama` : `compose.yml` et ses sauvegardes | `root`, `0755` | rôle ollama |
| `/srv/compose/llama-server` | Projet Compose `llama-server` : `compose.yml` et ses sauvegardes | `root`, `0755` | [rôle llama_server](../../ansible/roles/llama_server/tasks/main.yml) |
| `/srv/models/llama` | Fichiers GGUF, rangés par dépôt Hugging Face (`unsloth/Qwen4-35B-A3B-GGUF/UD-IQ4_XS/`). À côté de chaque fichier, son témoin `<fichier>.sha256`. Monté en lecture seule sur `/models` | `root`, `0755`, fichiers en `0644` | rôle llama_server |
| `/srv/models/llama/.telechargement` | Fichier partiel pendant un téléchargement (`-e llama_server_download=true`) | `root`, `0700` | rôle llama_server |
| `/srv/haru` | Essais de Haru : `hf`, `image`, `pont`, `voix` | `root`, `0755` | Hors Ansible, créé à la main |
| `/srv/voxtral` | Essais de Voxtral : `chaine`, `hf`, `image`, `modeles`, `questions` | `root`, `0755` | Hors Ansible, créé à la main |

Les anciens modèles restent dans `/srv/models/llama` : le rôle ne supprime rien. Les procédures sont dans [Moteurs de lab-forge](../exploitation/moteurs-de-lab-forge.md).

## lab-studio

`/srv` est un dossier de la racine, sur le volume LVM `ubuntu-vg/ubuntu-lv` du NVMe de la tour : aucun disque dédié n’y est monté.

| Chemin | Contenu | Droits | Géré par |
|---|---|---|---|
| `/srv/compose/ollama` | Projet Compose `ollama` : `compose.yml` et ses sauvegardes | `root`, `0755` | [rôle ollama](../../ansible/roles/ollama/tasks/main.yml) |
| `/srv/compose/home-assistant` | Projet Compose `home-assistant` : `compose.yml` et ses sauvegardes | `root`, `0755` | [rôle home_assistant](../../ansible/roles/home_assistant/tasks/main.yml) |
| `/srv/homeassistant` | Configuration et données de Home Assistant, montée sur `/config`. La configuration faite dans l’interface est dans `.storage` ([Configuration de Home Assistant](../exploitation/configuration-home-assistant.md)) | conservés tels quels | rôle home_assistant, conteneur `homeassistant` |
| `/srv/homeassistant/custom_components/agent_vocal`, `…/voix_llama` | Code des intégrations personnalisées Agent vocal et Voix llama, copié depuis le dépôt | `root`, fichiers `0644`, dossiers `0755` | [rôle home_assistant](../../ansible/roles/home_assistant/tasks/main.yml), qui redémarre Home Assistant quand le code change |
| `/srv/homeassistant/voix_llama/reference.wav` | Extrait SIWIS lu par Voix llama, vu comme `/config/voix_llama/reference.wav` | `root`, `0644` | rôle home_assistant, copié depuis `home_assistant_tts_reference` |
| `/srv/models/voix` | Modèles de la voix, copiés à la main ([Chaîne audio](../exploitation/chaine-audio.md#2-copier-les-modèles)) : `ggml-org/Qwen3-TTS-12Hz-1.7B-Base-GGUF/` avec les témoins `<fichier>.sha256`, `istupakov/parakeet-tdt-0.6b-v3-onnx/`, `references/siwis-fr-24k/extraits/`. Monté en lecture seule sur `/models` dans `llama-server` ; le dossier de Parakeet, sur `/data/nemo-parakeet-tdt-0.6b-v3` dans `parakeet` | `root`, `0755`, fichiers en `0644` | [rôle llama_server](../../ansible/roles/llama_server/tasks/main.yml) pour Qwen3-TTS ; sommes de Parakeet vérifiées par le rôle home_assistant |
| `/srv/compose/llama-server` | Projet Compose `llama-server` : `compose.yml` et ses sauvegardes | `root`, `0755` | rôle llama_server |
| `/srv/wyoming/whisper` | Modèles de Whisper, montés sur `/data` | conservés tels quels | rôle home_assistant, conteneur `whisper` |
| `/srv/wyoming/piper` | Voix de Piper, montées sur `/data` | conservés tels quels | rôle home_assistant, conteneur `piper` |
| Volume Docker `ollama` | Modèles Ollama, montés sur `/root/.ollama`. Gardé pendant l’arrêt d’Ollama | Docker | Volume externe préservé par le rôle ollama |
| `/home/studio/wyoming-satellite` | Clone et environnement Python du satellite | `studio` | [rôle wyoming_satellite](../../ansible/roles/wyoming_satellite/tasks/main.yml) |

Ansible crée les dossiers de données s’ils manquent, mais ne modifie pas leurs droits : les conteneurs y écrivent avec leurs propres comptes. Seuls les dossiers sous `/srv/compose`, qui ne contiennent que la configuration Compose, reçoivent des droits fixés.

Le volume `ollama` est stocké dans le dossier de données de Docker, à son emplacement par défaut, `/var/lib/docker` : le rôle Docker de la tour ne le déplace pas. Avant chaque déploiement, les rôles `ollama` et `home_assistant` vérifient que les conteneurs existants appartiennent bien à leur projet Compose et utilisent les mêmes dossiers ou volumes de données. Ils s’arrêtent en cas d’écart.

**Pour vérifier** — `ansible/roles/data_disk/tasks/main.yml`, `ansible/roles/docker/tasks/main.yml`, `ansible/playbooks/diagnostics/lire-nas.yml`.

[Architecture](index.md) · [Documentation du homelab](../index.md)
