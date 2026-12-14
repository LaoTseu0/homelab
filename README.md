# Homelab

Le homelab s’administre depuis le PC Windows. Ubuntu sous WSL exécute Ansible et se connecte aux machines Linux par SSH. Ansible configure les hôtes et déploie les services Docker Compose.

La documentation commence par le [sommaire du manuel](doc/index.md). Accès directs : [Déployer](doc/exploitation/deployer.md) · [Remettre le NAS en service](doc/exploitation/remettre-le-nas-en-service.md).

La configuration déployable se trouve dans [`ansible/`](ansible/). L’[inventaire](ansible/inventory.yml) indique les cibles SSH, [`group_vars/`](ansible/group_vars/) et [`host_vars/`](ansible/host_vars/) contiennent leurs variables. [`roles/`](ansible/roles/) rassemble des rôles réutilisables, un par fonction (Samba, Docker, Ollama…), et chaque machine a son playbook dans [`playbooks/`](ansible/playbooks/) : la liste des rôles qu’elle reçoit.

## Informations absentes des procédures

Les procédures ne contiennent que ce qui a été relevé ou vérifié. Ces éléments manquent encore :

- **[Remettre le NAS en service](doc/exploitation/remettre-le-nas-en-service.md) :** le réglage du HAT, à relever sur le Pi actuel ; la procédure de sauvegarde et son test de restauration.
- **[Publier une version d’image](doc/exploitation/publier-une-image.md) :** ce qu’il faut faire si le `push` échoue, ou si le digest précédent n’est plus dans le registry.
- **[Ajouter ou modifier un tableau de bord Grafana](doc/exploitation/tableaux-de-bord.md) :** l’effet d’un déploiement de Grafana sur les tableaux de bord ouverts, s’il y en a un.
- **[Préparer un satellite vocal](doc/exploitation/satellite-vocal.md) :** le retour au firmware USB d’origine du XVF.
