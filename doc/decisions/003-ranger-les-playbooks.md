---
id: decisions.003-ranger-les-playbooks
type: decision
domain: decisions
status: accepted
---

# 003 — Ranger les playbooks et charger ansible.cfg

**Statut :** accepté.
**Date :** novembre 2026.

## Contexte

Les playbooks des machines s’appelaient `configurer-nas.yml`, `configurer-passerelle.yml` et `configurer-lab-studio.yml`, à la racine d’`ansible/`, à côté de l’inventaire, des variables et des rôles. Ce nommage n’est pas l’usage courant, et la racine se remplit avec chaque nouvelle machine.

Déplacer les playbooks dans un sous-dossier casse deux recherches d’Ansible, qui partent du dossier du playbook : les rôles (`roles/`) et les fichiers lus par `lookup('file')` (`files/`). La [décision 001](001-decoupage-des-roles.md) avait écarté `ansible.cfg`, parce qu’Ansible ignore ce fichier dans un dossier accessible en écriture à tous, ce qui est le cas de `/mnt/c` sous WSL.

## Options examinées

- **Corriger les droits de `/mnt/c`** avec les options de montage de WSL : un réglage du poste admin, invisible dans le dépôt.
- **Passer `ANSIBLE_ROLES_PATH` à chaque commande** : facile à oublier.
- **Garder les playbooks à la racine** : la racine mélange les playbooks et la configuration.

## Choix et motif

- Les playbooks des machines vont dans `ansible/playbooks/`, nommés d’après le nom d’inventaire : `nas.yml`, `lab-1.yml`, `lab-studio.yml`, puis `lab-forge.yml`. Les diagnostics vont dans `playbooks/diagnostics/`.
- `site.yml` reste à la racine d’`ansible/`, selon la convention Ansible, et importe ces playbooks.
- `ansible/ansible.cfg` fixe l’inventaire et `roles_path`. Il est chargé par la variable `ANSIBLE_CONFIG`, déclarée dans la section `[env]` de `mise.toml` : une configuration désignée explicitement n’est pas ignorée, même dans un dossier accessible à tous.
- Les chemins de fichiers des variables passent par `{{ inventory_dir }}/files/…`, indépendant du dossier du playbook.

## Conséquences

- Les commandes se lancent depuis `ansible/`, sans `-i inventory.yml` : `ansible-playbook playbooks/nas.yml`.
- mise doit être activé dans le shell, ce qui est le cas sous WSL. Sinon, exporter `ANSIBLE_CONFIG` à la main.
- Les anciennes commandes `configurer-*.yml` de la documentation et des notes ne fonctionnent plus.

**Pour vérifier** — `ansible/ansible.cfg`, `ansible/mise.toml`, `ansible/site.yml`.

[Décisions](index.md) · [Documentation du homelab](../index.md)
