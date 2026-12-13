# Réseau

Les schémas des branchements et des échanges sont dans [Topologie physique](topologie-physique.md) et [Topologie logique](topologie-logique.md).

## Adressage

La Bbox fournit l’accès Internet et le DHCP côté Maison. Le profil NetworkManager `homelab-lan` du Pi 4 utilise `ipv4.method shared` sur `eth0`. Le Pi 4 fournit le DHCP, le relais DNS et le NAT IPv4 côté Homelab. Les échanges entre les machines du Homelab passent directement par le switch.

| Machine                    | Interface      | Adresse           | Attribution                                                  |
| -------------------------- | -------------- | ----------------- | ------------------------------------------------------------ |
| Pi 4                       | `wlan0`        | `192.168.1.84`    | Dernier bail Bbox observé                                    |
| Pi 4                       | `eth0`         | `192.168.50.1/24` | IP fixe                                                      |
| NAS                        | `eth0`         | `192.168.50.198`  | Réservation DHCP, MAC `2c:cf:67:1e:b3:4b`                    |
| PC admin                   | Ethernet       | `192.168.50.68`   | Réservation DHCP, MAC `08:bf:b8:2d:d1:e4`                    |
| `lab-studio`               | `enp4s0`       | `192.168.50.252`  | Réservation DHCP, MAC `04:d9:f5:88:87:0c`                    |
| `lab-forge`                | `enp12s0`      | `192.168.50.135`  | Réservation DHCP, MAC `d8:43:ae:ba:d9:32`                    |
| Switch TL-SG108PE          | Administration | `192.168.50.232`  | Réservation DHCP, MAC TP-Link `30:68:93:1e:1a:54`            |
| Point d’accès RT-AX86U Pro | Port WAN       | `192.168.50.119`  | Réservation DHCP, MAC `60:cf:84:58:22:08`                    |
| Satellite vocal            | Wi-Fi          | `192.168.50.222`  | Bail dynamique du Pi 4, non réservé. MAC `68:ee:8f:50:b2:c8` |

### Wi-Fi du Homelab

Le RT-AX86U Pro, en mode point d’accès, prolonge le réseau Homelab en Wi-Fi 2,4 GHz (WPA2). Il ne fait ni routage ni DHCP : ses clients reçoivent une adresse du Pi 4 et sont sur le même réseau que les machines câblées. Validé le 2 décembre 2026 depuis un téléphone : bail du Pi 4, DNS et accès à Grafana. Ce Wi-Fi remplace la barrière physique du switch : voir la [décision 005](../decisions/005-wifi-du-homelab.md).

### DHCP et DNS du Homelab

En mode `shared`, NetworkManager lance lui-même un **dnsmasq** sur `eth0`. Ce dnsmasq est à la fois le serveur DHCP et le serveur DNS du Homelab :

- **DHCP** : il prête les adresses de `192.168.50.10` à `192.168.50.254`, pour des baux d’une heure (`--dhcp-range=…,3600`). Une machine allumée renouvelle son bail à mi-parcours et garde son adresse.
- **DNS** : il relaie les requêtes Internet vers l’amont et répond lui-même pour les machines à qui il a prêté une adresse. C’est pourquoi `lab-studio` se résout sans fichier `hosts`.

Le [rôle dnsmasq_lan](../../ansible/roles/dnsmasq_lan/tasks/main.yml) complète ce dnsmasq. Il dépose `homelab.conf` dans `/etc/NetworkManager/dnsmasq-shared.d/`, le dossier que NetworkManager passe à dnsmasq (`--conf-dir`). Les valeurs sont dans les [variables du Pi 4](../../ansible/host_vars/lab-1.yml) :

- **Domaine `home.arpa`** (`homelab_domain`, réservé aux réseaux domestiques par la RFC 8375). `domain=` l’annonce aux clients par le DHCP, et `local=` empêche que ces noms partent vers la Bbox. Chaque machine répond en `lab-studio` et en `lab-studio.home.arpa`.
- **Réservations** : chaque ligne `dhcp-host=<MAC>,<IP>,<nom>` fixe l’adresse d’une carte réseau et le nom publié dans le DNS.
- **Le Pi 4 lui-même** : il a une IP fixe sur `eth0`, hors DHCP. Une ligne `host-record` le publie en `lab-1.home.arpa`.

dnsmasq ne relit ce dossier qu’à son démarrage. Quand le fichier change, le rôle réactive donc le profil `homelab-lan`, ce qui coupe le réseau Homelab quelques secondes.

**Pourquoi le domaine est nécessaire sous Windows :** un nom sans point, sur un PC sans suffixe DNS, n’est jamais envoyé au DNS par Windows. Il n’est cherché que par diffusion locale (mDNS, LLMNR). Avec le domaine annoncé par le DHCP, Windows complète `lab-studio` en `lab-studio.home.arpa` et pose la question au DNS. Linux, et donc WSL, envoie déjà les noms sans point au DNS. Pour qu’un PC reçoive le domaine sans attendre le renouvellement de son bail : `ipconfig /renew`.

Toutes les adresses de ce tableau sont définies une seule fois, dans les [variables communes](../../ansible/group_vars/all/main.yml) (`nas_address`, `lab_studio_address`…). Les réservations DHCP, le relais SMB et le registry y font référence. Pour changer une adresse, la modifier là, puis rejouer les playbooks concernés : `lab-1` pour la réservation et le relais, `nas` pour le registry et son certificat. Les adresses côté Maison sont attribuées par la Bbox et ne sont pas réservées par Ansible. [Variables HAProxy](../../ansible/host_vars/lab-1.yml) · [Variables NAS](../../ansible/host_vars/nas/main.yml) · [Inventaire Ansible](../../ansible/inventory.yml)

### Noms publiés par dnsmasq

Le dnsmasq du Pi 4 publie ces noms. Chacun répond en nom court et en nom complet :

| Nom complet            | Nom court    | Adresse          | Origine dans `homelab.conf` |
| ---------------------- | ------------ | ---------------- | --------------------------- |
| `lab-1.home.arpa`      | `lab-1`      | `192.168.50.1`   | `host-record` (IP fixe)     |
| `nas.home.arpa`        | `nas`        | `192.168.50.198` | `dhcp-host` (réservation)   |
| `lab-studio.home.arpa` | `lab-studio` | `192.168.50.252` | `dhcp-host` (réservation)   |
| `lab-forge.home.arpa`  | `lab-forge`  | `192.168.50.135` | `dhcp-host` (réservation)   |
| `pc-admin.home.arpa`   | `pc-admin`   | `192.168.50.68`  | `dhcp-host` (réservation)   |
| `switch.home.arpa`     | `switch`     | `192.168.50.232` | `dhcp-host` (réservation)   |
| `ap-wifi.home.arpa`    | `ap-wifi`    | `192.168.50.119` | `dhcp-host` (réservation)   |

- **Le nom d’une réservation n’existe qu’une fois le bail pris.** dnsmasq ne publie un nom `dhcp-host` qu’une fois que la machine a reçu son adresse du Pi 4. Seul `lab-1`, déclaré par `host-record`, répond sans condition.
- **Tout le reste de `home.arpa` répond « n’existe pas ».** À cause de `local=/home.arpa/`, un nom absent de ce tableau n’est jamais transmis à la Bbox.
- **Les baux dynamiques ne sont pas dans ce tableau.** Une machine sans réservation, comme le satellite vocal, n’est publiée que sous le nom qu’elle envoie elle-même dans sa demande DHCP, quand elle en envoie un.

Pour publier une nouvelle machine, ajouter une entrée à `dnsmasq_lan_reservations` (ou `dnsmasq_lan_host_records` pour une IP fixe) dans les [variables du Pi 4](../../ansible/host_vars/lab-1.yml), puis rejouer le playbook `lab-1`. Ce tableau décrit la configuration du dépôt. Il n’a pas été comparé au dnsmasq en service.

## Flux

| Destination | Port | Usage et accès |
|---|---|---|
| Pi 4, LAN | 22/TCP | Administration depuis le PC admin via l’alias SSH `lab-1` |
| Pi 4, LAN | 67/UDP, 53/UDP et TCP | DHCP et relais DNS pour le Homelab |
| Pi 4, côté Bbox | 445/TCP | HAProxy filtre les deux IP source autorisées puis transmet au NAS |
| NAS | 22/TCP | Administration via l’alias SSH `pinas` et accès Git de `lab-studio` via `agent0` |
| NAS | 445/TCP | Samba. Accès direct depuis le PC admin, accès des téléphones via le Pi 4 |
| NAS | 5000/TCP, TLS | Registry de publication. Le compte `publisher` peut publier et lire les images |
| NAS | 5001/TCP, TLS | Registry de téléchargement. Lecture confirmée depuis `lab-studio` |
| `lab-studio` | 22/TCP | Administration SSH depuis le PC admin via l’alias SSH `lab-studio` |
| `lab-forge` | 22/TCP | Administration SSH depuis le PC admin, avec l’alias `lab-forge` sous Windows et sous WSL |
| `lab-studio` | 8123/TCP | Interface Home Assistant. Accès depuis le PC admin via `http://192.168.50.252:8123` |
| `lab-studio` | 11434/TCP | API Ollama, publiée par Compose |
| `lab-studio` | 10200, 10300, 10400/TCP | Piper, Whisper et openWakeWord, publiés par Compose |
| `lab-forge`, adresse Homelab | 8080/TCP | llama-server : API compatible OpenAI (`/v1`), interface web de chat, `/health` et `/metrics` lu par Prometheus. Démarré au besoin, sans authentification. Accès confirmé depuis le PC admin le 5 décembre 2026 |
| `lab-forge` | 11434/TCP | API Ollama, publiée par Compose. Bac à sable démarré au besoin, jamais en même temps que llama-server |
| Les quatre machines, adresse Homelab | 9100/TCP | Métriques de node_exporter, lues par Prometheus. Sur le Pi 4, écoute sur `eth0` seulement, jamais côté Bbox. Voir la [décision 004](../decisions/004-metriques.md) |
| `lab-studio`, `lab-forge`, adresse Homelab | 9835/TCP | Métriques des GPU NVIDIA (nvidia_gpu_exporter), lues par Prometheus. Sans authentification |
| NAS | 9090/TCP | Interface et API de Prometheus, publiées sur l’adresse Homelab. Sans authentification |
| NAS | 3000/TCP | Interface de Grafana, publiée sur l’adresse Homelab : `http://nas.home.arpa:3000`. Lecture sans connexion (rôle Viewer), pour l’[écran du NAS](../exploitation/ecran-du-nas.md). Modification avec le compte `admin`, mot de passe dans Vault |

Ce tableau décrit les flux configurés et les accès confirmés. Les ports publiés par Compose ne prouvent pas la présence de restrictions par IP. Aucun satellite n’utilise les ports de Piper, Whisper et openWakeWord. Compose des tours : [Ollama](../../ansible/roles/ollama/templates/compose.yml.j2) · [Home Assistant](../../ansible/roles/home_assistant/templates/compose.yml.j2) · [llama-server](../../ansible/roles/llama_server/templates/compose.yml.j2)

### Accès Samba via le relais

| Téléphone | IP Maison autorisée | Adresse SMB | Compte Samba |
|---|---|---|---|
| Antho | `192.168.1.101` | `smb://192.168.1.84/antho` | `antho` |
| Océane | `192.168.1.127` | `smb://192.168.1.84/Oceane` | `oce` |

Samba vérifie les comptes et les droits sur les partages. Depuis Windows sur le réseau Homelab, l’accès direct à `\\192.168.50.198\antho` est confirmé. L’écoute du relais a été vérifiée. Les tests d’ouverture depuis les deux téléphones et de refus depuis un troisième appareil restent à consigner.
