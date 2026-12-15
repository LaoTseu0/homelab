---
id: decisions.001-decoupage-des-roles
type: decision
domain: decisions
status: accepted
---

# 001 — Découper les rôles Ansible par fonction

**Statut :** accepté, déployé sur les machines le 22 novembre 2026. Le rangement des playbooks et le refus d’`ansible.cfg` sont remplacés par la [décision 003](003-ranger-les-playbooks.md).
**Date :** novembre 2026.

## Contexte

Les rôles `nas` et `lab-studio` portaient le nom d’une machine et mélangeaient plusieurs responsabilités : montage du disque, Samba, Git, GPU, services applicatifs. Le playbook de la tour contenait aussi une grande partie de la logique, et Docker était décrit par deux variantes. Réutiliser une de ces fonctions sur une nouvelle machine demandait de copier du code.

## Options examinées

- **Rôles profils dédiés :** une couche d’indirection sans bénéfice pour quelques machines, les playbooks remplissent déjà cette fonction.
- **Groupes d’inventaire immédiats :** aucune variable n’est encore partagée par un sous-ensemble de machines. Ils seront ajoutés avec une seconde machine GPU. *Note du 15 décembre 2026 :* `lab-forge` est arrivé sans eux. L’inventaire n’a toujours que le groupe `all`, et chaque tour garde ses variables dans son propre `host_vars`, au prix de quelques doublons, comme `ollama_image`.
- **`ansible.cfg` dans le dépôt :** Ansible l’ignore dans un dossier accessible en écriture à tous, ce qui est le cas de `/mnt/c` sous WSL avec la configuration actuelle.

## Choix et motif

- Chaque rôle représente **une capacité** : `samba`, `docker`, `nvidia_gpu`, `ollama`…
- Chaque rôle déclare son interface dans `defaults/main.yml`.
- Les playbooks `configurer-*.yml` servent de **profils** : ils listent seulement les rôles d’une machine.
- Ollama et Home Assistant deviennent deux projets Compose. Ollama a son propre cycle de vie, tandis que Whisper, Piper et openWakeWord n’existent que pour la chaîne vocale de Home Assistant.

## Conséquences

- Une nouvelle machine se compose à partir de rôles existants, et une application peut être livrée seule avec un tag.
- Le changement de projet Compose impose une migration ponctuelle et une courte coupure des services de la tour.
- Le nombre de rôles augmente, donc l’ordre d’application dans les profils devient important : par exemple `docker` avant `nvidia_gpu`.

**Pour vérifier** — `ansible/roles/`, `ansible/playbooks/`.

[Décisions](index.md) · [Documentation du homelab](../index.md)
