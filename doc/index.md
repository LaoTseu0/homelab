# Documentation du homelab

Manuel d’infrastructure du homelab : machines, réseau, services, procédures d’exploitation et choix techniques. Il s’adresse à l’administrateur, qui agit depuis le PC admin avec Ansible sous WSL. Le dépôt est servi par le NAS : si le NAS est en panne, consulter le clone du PC admin.

## Où chercher ?

| Question | Page |
| --- | --- |
| Quel équipement, service, adresse ou volume intervient ? | [Architecture](architecture/index.md) |
| Le NAS est indisponible. Par où reprendre ? | [Remettre le NAS en service](exploitation/remettre-le-nas-en-service.md) |
| Comment déployer, publier une image, changer de moteur ou modifier un tableau de bord ? | [Exploitation](exploitation/index.md) |
| Qu’est-ce qui donne root sur les machines ? | [Sécurité des accès](exploitation/securite.md) |
| Un mot de passe sudo est perdu. Comment le reprendre ? | [Réinitialiser un mot de passe sudo perdu](exploitation/reinitialiser-un-mot-de-passe.md) |
| Pourquoi llama.cpp a-t-il été choisi sur `lab-forge` ? | [006 — Servir les modèles de `lab-forge` avec llama.cpp](decisions/006-moteur-llm-de-lab-forge.md) |
| Quelles autres décisions structurent le homelab ? | [Décisions](decisions/index.md) |
| Qu’a-t-on effectivement mesuré sur les modèles ? | [Comparatif des configurations LLM](benchmark/comparatif.md) |
| Quelles évolutions sont envisagées ? | [Projets](projets/index.md) |

## Organisation

- `architecture/` décrit comment l’infrastructure est construite.
- `exploitation/` rassemble les procédures à suivre.
- `decisions/` explique pourquoi un choix a été fait, avec ses compromis.
- `benchmark/` consigne les mesures relevées, avec leur configuration.
- `projets/` décrit des pistes d’amélioration qui ne sont pas encore validées : leur intérêt, leurs prérequis et les écarts avec les besoins en entreprise.
- `prive/` contient des notes personnelles locales. Ce dossier est ignoré par Git.
