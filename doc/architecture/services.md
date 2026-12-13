# Services

Services hébergés par chaque machine, tels que les déploient les playbooks Ansible. Le matériel est décrit dans [Machines](machines.md), les adresses et les restrictions d’accès dans [Réseau](reseau.md).

Le port indiqué entre parenthèses est celui sur lequel on contacte le service, tel que le fixent les rôles Ansible. Un service sans port n’écoute pas sur le réseau.

Liste comparée le 13 décembre 2026 aux services actifs et aux ports en écoute sur les quatre machines. À cette date, llama-server et Ollama étaient arrêtés sur `lab-forge`, comme prévu pour des moteurs démarrés au besoin. Les conteneurs du NAS n’ont pas été listés, faute de droits Docker. Leurs ports en écoute confirment toutefois Grafana, Prometheus et le registry.

## NAS — `nas`

- Docker
- Samba (`445/TCP`) : partages personnels SMB. Avec les réglages par défaut de Debian, `smbd` écoute aussi sur `139/TCP` et `nmbd` sur `137-138/UDP` (NetBIOS)
- Git (`22/TCP`, SSH) : dépôts servis par SSH, dont le second cerveau
- Registry Distribution (`5000/TCP` en publication, `5001/TCP` en téléchargement, TLS) : registry d’images privé, en conteneur
- Prometheus (`9090/TCP`) : collecte des métriques du homelab, en conteneur
- Grafana (`3000/TCP`, `http://nas.home.arpa:3000`) : tableaux de bord sur Prometheus, en conteneur
- Kiosque : tableau de bord Grafana en plein écran sur la sortie HDMI, avec cage et Chromium ([Écran du NAS](../exploitation/ecran-du-nas.md))
- node_exporter (`9100/TCP`) : métriques du système

Rôles appliqués dans le [playbook du NAS](../../ansible/playbooks/nas.yml), réglages dans les [variables NAS](../../ansible/host_vars/nas/main.yml).

Installés avec Raspberry Pi OS, sans rôle Ansible : le serveur SSH (`22/TCP`), avahi-daemon (mDNS, `5353/UDP`), bluetooth, cron et systemd-timesyncd, actifs.

## Passerelle — `lab-rpi4-1`

- NetworkManager : passerelle entre le Wi-Fi de la Bbox et l’Ethernet du Homelab
- dnsmasq (`53/UDP et TCP` pour le DNS, `67/UDP` pour le DHCP, sur `eth0`) : DHCP et DNS du Homelab, lancé par NetworkManager
- HAProxy (`445/TCP`, côté réseau Maison) : relais SMB du réseau Maison vers le NAS
- node_exporter (`9100/TCP`) : métriques du système, publiées côté Homelab seulement

Rôles appliqués dans le [playbook de la passerelle](../../ansible/playbooks/lab-1.yml), réglages dans les [variables de la passerelle](../../ansible/host_vars/lab-1.yml).

Installés avec Raspberry Pi OS, sans rôle Ansible : le serveur SSH (`22/TCP`), avahi-daemon (mDNS, `5353/UDP`), bluetooth, cron et systemd-timesyncd, actifs.

## Tour — `lab-studio`

- Docker
- Ollama (`11434/TCP`) : petit modèle sur la 2060, en conteneur
- Home Assistant (`8123/TCP`) et sa chaîne vocale : Whisper (`10300/TCP`), Piper (`10200/TCP`) et openWakeWord (`10400/TCP`), en conteneurs
- wyoming-satellite (`10700/TCP`) : ancien satellite USB relié à Home Assistant, désactivé (`wyoming_satellite_active: false`)
- node_exporter (`9100/TCP`) : métriques du système
- nvidia_gpu_exporter (`9835/TCP`) : métriques du GPU

Rôles appliqués dans le [playbook de lab-studio](../../ansible/playbooks/lab-studio.yml), réglages dans les [variables de lab-studio](../../ansible/host_vars/lab-studio.yml).

Installés avec Ubuntu Server, sans rôle Ansible : le serveur SSH (`22/TCP`, `ssh.service`), chrony, cron et unattended-upgrades, actifs ; fwupd, lancé seulement à la demande ; `lxd-installer`, qui n’installerait LXD qu’au premier appel de `lxc`.

## Seconde tour — `lab-forge`

- Docker, avec ses données sur `/srv`
- llama.cpp (`llama-server`, `8080/TCP`) : moteur LLM principal sur la 4090, en conteneur, démarré au besoin. Modèle : Qwen4-35B-A3B, quant UD-IQ4_XS
- Ollama (`11434/TCP`) : moteur LLM bac à sable sur la 4090, en conteneur, démarré au besoin, jamais en même temps que llama.cpp ([décision 006](../decisions/006-moteur-llm-de-lab-forge.md), [procédures](../exploitation/moteurs-de-lab-forge.md))
- node_exporter (`9100/TCP`) : métriques du système
- nvidia_gpu_exporter (`9835/TCP`) : métriques du GPU

Rôles appliqués dans le [playbook de lab-forge](../../ansible/playbooks/lab-forge.yml), réglages dans les [variables de lab-forge](../../ansible/host_vars/lab-forge.yml).

Installés avec Ubuntu Server, sans rôle Ansible : le serveur SSH (`22/TCP`, démarré par `ssh.socket`), chrony, cron, unattended-upgrades et snapd (snap `hwctl`), actifs ; fwupd, lancé seulement à la demande ; `lxd-installer`, qui n’installerait LXD qu’au premier appel de `lxc`. LXD lui-même n’est pas installé.
