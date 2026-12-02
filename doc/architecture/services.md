# Services

Services hébergés par chaque machine, tels que les déploient les playbooks Ansible. Le matériel est décrit dans [Machines](machines.md), les adresses et les ports dans [Réseau](reseau.md).

## NAS — `nas`

- Samba : partages personnels SMB
- Git : dépôts servis par SSH, dont le second cerveau
- Registry Distribution : registry d’images privé, en conteneur
- Prometheus : collecte des métriques du homelab, en conteneur
- Grafana : tableaux de bord sur Prometheus, en conteneur
- Kiosque : tableau de bord Grafana en plein écran sur la sortie HDMI, avec cage et Chromium ([Écran du NAS](../exploitation/ecran-du-nas.md))
- node_exporter : métriques du système

Rôles appliqués dans le [playbook du NAS](../../ansible/playbooks/nas.yml), réglages dans les [variables NAS](../../ansible/host_vars/nas/main.yml).

## Passerelle — `lab-rpi4-1`

- NetworkManager : passerelle entre le Wi-Fi de la Bbox et l’Ethernet du Homelab
- dnsmasq : DHCP et DNS du Homelab, lancé par NetworkManager
- HAProxy : relais SMB du réseau Maison vers le NAS
- node_exporter : métriques du système, publiées côté Homelab seulement

Rôles appliqués dans le [playbook de la passerelle](../../ansible/playbooks/lab-1.yml), réglages dans les [variables de la passerelle](../../ansible/host_vars/lab-1.yml).

## Tour — `lab-studio`

- Docker
- Ollama : petit modèle sur la 2060, en conteneur
- Home Assistant et sa chaîne vocale : Whisper, Piper et openWakeWord, en conteneurs
- wyoming-satellite : ancien satellite USB relié à Home Assistant, désactivé (`wyoming_satellite_active: false`)
- node_exporter : métriques du système
- nvidia_gpu_exporter : métriques du GPU

Rôles appliqués dans le [playbook de lab-studio](../../ansible/playbooks/lab-studio.yml), réglages dans les [variables de lab-studio](../../ansible/host_vars/lab-studio.yml).

## Seconde tour — `lab-forge`

- Docker, avec ses données sur `/srv`
- Ollama : moteur LLM sur la 4090, en conteneur
- node_exporter : métriques du système
- nvidia_gpu_exporter : métriques du GPU
- Base du système : SSH, chrony, cron, fwupd et unattended-upgrades

Rôles appliqués dans le [playbook de lab-forge](../../ansible/playbooks/lab-forge.yml), réglages dans les [variables de lab-forge](../../ansible/host_vars/lab-forge.yml).
