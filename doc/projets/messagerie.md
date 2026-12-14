---
id: projets.messagerie
type: explanation
domain: projets
status: proposed
---

# Projet : boîte mail personnelle

**Statut :** piste. Rien n’est déployé.

Ce document compare deux façons d’avoir une boîte mail personnelle : la confier à un hébergeur, ou l’héberger dans le homelab. Il propose de séparer l’usage quotidien, chez un hébergeur, de l’apprentissage, dans le homelab.

## Accéder au homelab sans ouvrir de ports

Tailscale crée un réseau privé chiffré entre le Pi 5, le PC et le téléphone. Dans une configuration classique, aucune redirection de port n’est nécessaire sur la Bbox. Depuis l’extérieur, on peut alors administrer Debian ou consulter un serveur IMAP privé. Voir la [documentation de Tailscale](https://tailscale.com/kb).

**Limite :** Tailscale ne permet pas aux serveurs de messagerie extérieurs, comme Gmail ou Outlook, de livrer des messages au homelab. Une boîte qui reçoit du courrier d’Internet demande un relais de réception externe, ou un serveur SMTP joignable depuis Internet.

## Précautions sur la Bbox

- Garder le pare-feu activé.
- Ne pas mettre le Pi en DMZ.
- Ne pas activer l’administration de la Bbox depuis Internet.
- Désactiver l’UPnP s’il ne sert pas, pour éviter des ouvertures automatiques de ports.
- Mettre régulièrement à jour Debian et les logiciels du Pi.
- Se connecter en SSH par clé plutôt que par mot de passe.
- Sauvegarder régulièrement les données du Pi.

Isoler la machine de messagerie sur un réseau séparé limiterait les conséquences d’une compromission. Une VM est l’autre moyen de la contenir : voir [Machines virtuelles](virtualisation.md#ce-que-les-vm-apporteraient).

## Orientation proposée

| Usage | Où | Ce que cela demande |
| --- | --- | --- |
| Messagerie quotidienne | Chez un hébergeur (OVHcloud, Infomaniak ou un autre) | Un domaine et une boîte IMAP. Aucun port à ouvrir sur la Bbox |
| Laboratoire de messagerie | Dans le homelab, accessible par Tailscale | Debian, Docker et Tailscale, puis Postfix, Dovecot, DNS, pare-feu et supervision, sans exposer le réseau Maison |

Le laboratoire sert à apprendre le réseau et la sécurité d’une messagerie, sans faire dépendre la boîte quotidienne du homelab.

## Questions ouvertes

- La machine du laboratoire : le Pi 5, envisagé au départ, ou une VM de la [cible proposée](virtualisation.md#cible-proposée).
- L’hébergeur et le nom de domaine de la messagerie quotidienne.

[Projets](index.md) · [Documentation du homelab](../index.md)
