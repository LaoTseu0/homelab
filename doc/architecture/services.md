---
id: architecture.services
type: reference
domain: architecture
status: current
---

# Services

Services hébergés par chaque machine, tels que les déploient les playbooks Ansible. Le matériel est décrit dans [Machines](machines.md), les adresses et les restrictions d’accès dans [Réseau](reseau.md).

Les ports de chaque service, et qui peut les joindre, sont dans [Réseau](reseau.md#flux).

Liste comparée le 13 décembre 2026 aux services actifs et aux ports en écoute sur les quatre machines. À cette date, llama-server et Ollama étaient arrêtés sur `lab-forge`, comme prévu pour des moteurs démarrés au besoin. Les conteneurs du NAS n’ont pas été listés, faute de droits Docker. Leurs ports en écoute confirment toutefois Grafana, Prometheus et le registry.

## NAS — `nas`

- Docker
- Samba : partages personnels SMB, avec NetBIOS actif par défaut sous Debian
- Git : dépôts servis par SSH, dont le second cerveau
- Registry Distribution : registry d’images privé, en conteneur, avec un point d’accès de publication et un de téléchargement
- Prometheus : collecte des métriques du homelab, en conteneur
- Grafana (`http://nas.home.arpa:3000`) : tableaux de bord sur Prometheus, en conteneur
- Kiosque : tableau de bord Grafana en plein écran sur la sortie HDMI, avec cage et Chromium ([Écran du NAS](../exploitation/ecran-du-nas.md))
- node_exporter : métriques du système

Rôles appliqués dans le [playbook du NAS](../../ansible/playbooks/nas.yml), réglages dans les [variables NAS](../../ansible/host_vars/nas/main.yml).

Installés avec Raspberry Pi OS, sans rôle Ansible : le serveur SSH, avahi-daemon (mDNS), bluetooth, cron et systemd-timesyncd, actifs.

## Passerelle — `lab-rpi4-1`

- NetworkManager : passerelle entre le Wi-Fi de la Bbox et l’Ethernet du Homelab
- dnsmasq, sur `eth0` : DHCP et DNS du Homelab, lancé par NetworkManager
- HAProxy, côté réseau Maison : relais SMB du réseau Maison vers le NAS
- node_exporter : métriques du système, publiées côté Homelab seulement

Rôles appliqués dans le [playbook de la passerelle](../../ansible/playbooks/lab-1.yml), réglages dans les [variables de la passerelle](../../ansible/host_vars/lab-1.yml).

Installés avec Raspberry Pi OS, sans rôle Ansible : le serveur SSH, avahi-daemon (mDNS), bluetooth, cron et systemd-timesyncd, actifs.

## Tour — `lab-studio`

- Docker
- Ollama : un petit modèle de conversation et un modèle d’embeddings, en conteneur. **Arrêté** depuis la [décision 009](../decisions/009-chaine-audio-de-la-2060.md) (`ollama_start: false`) : la 2060 sert à la synthèse vocale
- llama.cpp (`llama-server`) : synthèse vocale Qwen3-TTS 1.7B (Q8_0) sur la 2060, en conteneur, démarré en permanence et préchauffé par Ansible ([procédures](../exploitation/chaine-audio.md)). Écrit le 17 décembre 2026, premier déploiement à faire
- Home Assistant et sa chaîne vocale : Whisper et Piper, en conteneurs. openWakeWord est encore déployé mais ne sert plus : le satellite détecte lui-même le mot d’activation
- Parakeet v3 : reconnaissance vocale en Wyoming, sur le CPU, en conteneur, en essai à côté de Whisper ([décision 009](../decisions/009-chaine-audio-de-la-2060.md))
- Agent vocal : intégration personnalisée de Home Assistant, déposée par le rôle `home_assistant`, qui envoie la phrase reconnue à llama-server sur `lab-forge` ([décision 007](../decisions/007-agent-vocal.md)). Écrit le 16 décembre 2026, premier déploiement à faire
- Voix llama : intégration personnalisée de Home Assistant, déposée par le rôle `home_assistant`. Elle fait lire les réponses par llama-server de `lab-studio`, avec la voix SIWIS ([décision 009](../decisions/009-chaine-audio-de-la-2060.md))
- Variable `OPENAI_BASE_URL` du conteneur Home Assistant : redirige l’intégration OpenAI de Home Assistant vers llama-server, au lieu d’api.openai.com
- wyoming-satellite : ancien satellite USB relié à Home Assistant, désactivé (`wyoming_satellite_active: false`)
- node_exporter : métriques du système
- nvidia_gpu_exporter : métriques du GPU

Rôles appliqués dans le [playbook de lab-studio](../../ansible/playbooks/lab-studio.yml), réglages dans les [variables de lab-studio](../../ansible/host_vars/lab-studio.yml).

Installés avec Ubuntu Server, sans rôle Ansible : le serveur SSH (`ssh.service`), chrony et cron, actifs ; unattended-upgrades, installé mais coupé par le rôle `nvidia_gpu` ([mises à jour de lab-studio](../exploitation/deployer.md#mises-à-jour-du-système-de-lab-studio)) ; fwupd, lancé seulement à la demande ; `lxd-installer`, qui n’installerait LXD qu’au premier appel de `lxc`.

## Seconde tour — `lab-forge`

- Docker, avec ses données sur `/srv`
- llama.cpp (`llama-server`) : moteur LLM principal sur la 4090, en conteneur, démarré au besoin. Modèle : Qwen4-35B-A3B, quant UD-IQ4_XS
- Ollama : moteur LLM bac à sable sur la 4090, en conteneur, démarré au besoin, jamais en même temps que llama.cpp ([décision 006](../decisions/006-moteur-llm-de-lab-forge.md), [procédures](../exploitation/moteurs-de-lab-forge.md))
- node_exporter : métriques du système
- nvidia_gpu_exporter : métriques du GPU

Rôles appliqués dans le [playbook de lab-forge](../../ansible/playbooks/lab-forge.yml), réglages dans les [variables de lab-forge](../../ansible/host_vars/lab-forge/main.yml).

Installés avec Ubuntu Server, sans rôle Ansible : le serveur SSH (démarré par `ssh.socket`), chrony, cron, unattended-upgrades et snapd (snap `hwctl`), actifs ; fwupd, lancé seulement à la demande ; `lxd-installer`, qui n’installerait LXD qu’au premier appel de `lxc`. LXD lui-même n’est pas installé.

**Pour vérifier** — `ansible/playbooks/nas.yml`, `ansible/playbooks/lab-1.yml`, `ansible/playbooks/lab-studio.yml`, `ansible/playbooks/lab-forge.yml`.

[Architecture](index.md) · [Documentation du homelab](../index.md)
