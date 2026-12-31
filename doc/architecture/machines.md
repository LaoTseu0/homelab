---
id: architecture.machines
type: reference
domain: architecture
status: current
---

# Machines

Relevé consolidé le 19 novembre 2026, complété le 28 novembre pour `lab-forge`. Les caractéristiques ci-dessous proviennent de relevés système, de tests réalisés dans le lab ou de la configuration Ansible en vigueur. Les valeurs marquées **à relever** restent à confirmer sur le matériel. Pour l’adressage et les ports, voir [Réseau](reseau.md). Les services hébergés sont listés dans [Services](services.md), et la répartition des rôles est expliquée dans la [décision 002](../decisions/002-repartition-des-roles.md).

## PC admin — `DESKTOP-61C28MN`

Relevé effectué directement sous Windows le 19 novembre 2026.

| Élément                  | Relevé                                                                                                              |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------- |
| Rôle                     | Administration du homelab                                                                                           |
| Ordinateur et carte mère | ASUS TUF Gaming F17 `FX707ZU4_TUF707ZU4`, carte mère ASUSTeK `FX707ZU4`                                             |
| Firmware                 | UEFI/BIOS `FX707ZU4.329`                                                                                            |
| Processeur               | Intel Core i7-12700H de 12e génération, 14 cœurs et 20 processeurs logiques                                         |
| RAM                      | 1 module Samsung `M471A2K43EB1-CWE`, 16 Gio, vitesse configurée de 3 200 MT/s                                       |
| GPU                      | Intel UHD Graphics, pilote `32.0.101.6790`. NVIDIA GeForce RTX 4050 Laptop GPU, 6 141 Mio visibles, pilote `610.88` |
| Stockage                 | SSD NVMe Micron 2400 `MTFDKBA512QFM`, 512 110 190 592 octets (~477 Gio)                                             |
| Interfaces réseau        | Realtek PCIe GbE Family Controller, Intel Wi-Fi 6 AX201 160 MHz                                                     |
| Système                  | Windows 11 Famille x64, version système `10.0.26200`                                                                |
| Control node             | Ubuntu sous WSL 2. [Versions et installation de Python et Ansible](../exploitation/deployer.md#depuis-le-pc-admin)  |

## NAS — `nas`

| Élément | Relevé |
|---|---|
| Rôle | Stockage des données et supervision |
| Carte et architecture | Raspberry Pi 5, ARM64, 8 Go de RAM (7,9 Gio visibles, relevé le 6 décembre). Swap de 2 Gio. Révision et version EEPROM à relever |
| Démarrage | microSD `/dev/mmcblk0` de 119,1 Gio visibles. `mmcblk0p1` monte `/boot/firmware`, `mmcblk0p2` porte la racine ext4 |
| Stockage de données | Crucial P310 `CT1000P310SSD8`, 1 To nominal, 931,5 Gio visibles. Une partition GPT en ext4 montée sur `/srv`. Montage et contenu dans [Volumes](volumes.md) |
| Contrôleur de stockage | HAT PCIe/NVMe Seeed Studio. Modèle exact, réglages PCIe et liaison négociée à relever |
| Système | Raspberry Pi OS 64 bits, base Debian Trixie. Version du noyau à relever |

## Passerelle — `lab-rpi4-1`

| Élément | Relevé |
|---|---|
| Rôle | Passerelle réseau, DHCP et DNS |
| Carte | Raspberry Pi 4 Model B. Révision et RAM à confirmer sur la passerelle |
| Réseau | Wi-Fi intégré côté Bbox, Ethernet côté Homelab |
| À relever | Révision de la carte, RAM, support et capacité de démarrage, OS, noyau, EEPROM, alimentation et refroidissement |

## Tour — `lab-studio`

| Élément    | Relevé                                                                                                                                               |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| Rôle       | Orchestration                                                                                                                                        |
| Système    | Ubuntu 26.04, x86-64. Noyau `7.0.0-43-generic` observé le 1er décembre                                                                               |
| Carte mère | ASUS TUF B450-PLUS GAMING, socket AM4                                                                                                                |
| GPU        | NVIDIA GeForce RTX 2060 Rev. A, TU106, ID PCI `10de:1f08`, 6 144 Mio. Pilote `595.99.02` et branche Ubuntu `595-open` validés le 18 novembre         |
| Stockage   | NVMe Crucial P5 Plus `CT1000P5PSSD8`, 1 To nominal, 931,5 Gio visibles                                                                               |
| À relever  | Modèle CPU exact, RAM et références des modules, BIOS, modèle du watercooling, contrôleur Ethernet, alimentation, boîtier et versions Docker/Compose |

## Seconde tour — `lab-forge`

Anciennement `jarvis-core`. Ubuntu Server a été réinstallé le 28 novembre 2026, et le relevé a été fait le même jour par SSH, avec sudo. La tour est dans l’[inventaire Ansible](../../ansible/inventory.yml). Ses rôles sont listés dans le [playbook de lab-forge](../../ansible/playbooks/lab-forge.yml), et ses réglages dans les [variables de lab-forge](../../ansible/host_vars/lab-forge/main.yml).

| Élément                | Relevé                                                                                                                                                                                                                                                           |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Rôle                   | Calcul LLM                                                                                                                                                                                                                                                       |
| Carte mère et firmware | MSI MAG B650 TOMAHAWK WIFI (`MS-7D75`) rév. 1.0, firmware `1.Q0` du 19 mai 2026                                                                                                                                                                                  |
| Processeur             | AMD Ryzen 9 7900X, 12 cœurs et 24 threads. Virtualisation AMD-V disponible                                                                                                                                                                                       |
| RAM                    | 64 Go en 2 × 32 Go DDR5 Corsair `CMH64GX5M2B6000Z30`, à 6 000 MT/s configurés. 60 Gio visibles. Swap de 8 Gio                                                                                                                                                    |
| GPU                    | NVIDIA GeForce RTX 4090 Aorus (AD102) en `01:00.0`, avec son propre watercooling, alimenté par la carte. Pilote de la branche `595-open`, installé par le rôle `nvidia_gpu` ; `nvidia-smi` répond le 1er décembre. iGPU AMD Raphael en `10:00.0` pour la console |
| Stockage               | NVMe WD_BLACK SN850X 4 To, 3,6 Tio visibles. Partitions EFI (1 Gio) et `/boot` (2 Gio), puis le groupe LVM `ubuntu-vg` : racine `ubuntu-lv` de 100 Gio, et `data` de 3 Tio monté sur `/srv` ([Volumes](volumes.md#lab-forge)). Relevé le 6 décembre                                                    |
| Contrôleurs            | Deux contrôleurs SATA : AMD 600 Series et ASMedia ASM1061/1062. Aucun disque SATA branché                                                                                                                                                                        |
| Interfaces réseau      | Realtek RTL8125 2.5GbE `enp12s0`, active. Wi-Fi `wlp13s0`, inactive                                                                                                                                                                                              |
| À relever              | Alimentation                                                                                                                                                                                                                                                     |

## Satellite vocal — prototype

| Élément | Relevé |
|---|---|
| Rôle | Satellite vocal de Home Assistant : détection du mot d’activation, micro et haut-parleur |
| Matériel | ReSpeaker XVF3800 4 micros, avec boîtier et XIAO ESP32-S3 (révision v0.2, PSRAM de 8 Mo) |
| Firmware du XVF | À relever |
| Firmware du XIAO | ESPHome, avec microWakeWord : le mot d’activation « Okay Nabu » est détecté sur le satellite. Constaté le 16 décembre 2026 ; projet d’origine et version à relever. Il remplace le croquis de test WebSocket de Seeed (`xvf_ws_test`) du 2 décembre |
| Home Assistant | Intégration ESPHome, appareil « Satellite vocal ». Home Assistant se connecte à son API ESPHome, chiffrée, sur le port 6053 |
| Réseau | Wi-Fi `homelab-iot` du point d’accès. Adresse et MAC dans [Réseau](reseau.md#adressage) |
| Alimentation | USB-C du XVF et USB-C du XIAO |
| Procédure | [Préparer un satellite vocal](../exploitation/satellite-vocal.md) |

## Équipements réseau

| Équipement | État relevé |
|---|---|
| Bbox | Routeur du réseau Maison. Modèle exact et firmware à relever |
| TP-Link TL-SG108PE | Switch Ethernet du Homelab. Adresse de l’interface d’administration dans [Réseau](reseau.md#adressage). Révision matérielle et firmware à relever |
| ASUS RT-AX86U Pro | Point d’accès Wi-Fi du Homelab, en mode point d’accès, branché au switch par son port WAN. Ancien relais Wi-Fi. Firmware à relever |

## Compléter les relevés

Depuis le dossier Ansible sous WSL, lancer `ansible-playbook playbooks/diagnostics/inventorier.yml --ask-vault-pass`. Le playbook relève la distribution, le noyau, le CPU, la RAM visible, les disques, les interfaces et les composants PCI/USB détectés. Il utilise les accès SSH existants. Les références de l’alimentation, du HAT et du refroidissement se vérifient sur les étiquettes ou les composants.

**Pour vérifier** — `ansible/inventory.yml`, `ansible/playbooks/diagnostics/inventorier.yml`.

[Architecture](index.md) · [Documentation du homelab](../index.md)
