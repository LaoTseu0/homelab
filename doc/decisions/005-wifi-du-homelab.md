---
id: decisions.005-wifi-du-homelab
type: decision
domain: decisions
status: accepted
---

# 005 — Donner un Wi-Fi au réseau Homelab

**Statut :** expérimental. Validé le 2 décembre 2026 ; l’isolation des clients Wi-Fi reste à décider.
**Date :** décembre 2026.

## Contexte

- Le réseau Homelab n’avait pas de Wi-Fi : on n’y entrait que par un câble sur le switch.
- Les futurs satellites vocaux (XIAO ESP32-S3) se connectent en Wi-Fi 2,4 GHz et doivent joindre `lab-studio`.
- Sur le Wi-Fi de la Bbox, ils seraient bloqués : le NAT du Pi 4 laisse passer le Homelab vers la Maison, pas l’inverse.

## Options examinées

- **Wi-Fi de la Bbox et relais HAProxy sur le Pi 4**, sur le modèle du relais SMB : une règle par service et l’audio qui traverse le réseau Maison.
- **Route statique sur la Bbox vers le Homelab** : ouvre le Homelab à tout le réseau Maison, et le support par la Bbox n’est pas vérifié.

## Choix et motif

- **Le RT-AX86U Pro, inutilisé, devient point d’accès du Homelab.** Mode point d’accès, port WAN branché sur le switch, Wi-Fi 2,4 GHz en WPA2.
- **Le Pi 4 reste seul à fournir le DHCP et le DNS.** Le point d’accès a sa réservation dans `dnsmasq_lan` (`ap-wifi`, `192.168.50.119`), comme ses futurs clients fixes.

## Compromis accepté pour l’instant

**La barrière physique disparaît.** Le Pi 4 ne filtre pas le trafic interne : un client Wi-Fi voit tous les services du Homelab, dont ceux sans authentification (Ollama, Prometheus, Grafana en lecture). Le mot de passe Wi-Fi est la seule protection.

L’isolation sera décidée avec le protocole des satellites : RT-AX en mode routeur si les satellites ouvrent eux-mêmes leurs connexions, ou VLAN dédié filtré par le Pi 4 sinon. L’adressage sera revu en même temps.

**Pour vérifier** — `ansible/host_vars/lab-1.yml`.

[Décisions](index.md) · [Documentation du homelab](../index.md)
