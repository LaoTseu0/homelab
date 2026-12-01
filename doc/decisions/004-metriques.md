# 004 — Collecter les métriques avec Prometheus et node_exporter

**Statut :** accepté. La phase 1 est déployée sur les quatre machines depuis le 30 novembre 2026 ; les phases 2 à 4 restent à faire.
**Date :** novembre 2026.

## Contexte

Le [playbook de vérification](../../ansible/playbooks/diagnostics/verifier.yml) dit si le homelab fonctionne au moment où on le lance. Il ne dit pas comment les machines se portent dans le temps : remplissage du NVMe, charge, températures, trafic Internet. Prometheus est l’outil de référence pour ces questions, et la compétence à acquérir est de comprendre son modèle et d’écrire du PromQL.

Les notifications, par téléphone ou par mail, sont reportées : le moyen de communication n’est pas encore choisi.

## Décision

- **node_exporter sur les quatre machines**, installé par le rôle [node_exporter](../../ansible/roles/node_exporter/tasks/main.yml) : binaire officiel à version fixée, archive vérifiée par sa somme SHA-256, service systemd sur l’hôte.
- **Chaque node_exporter écoute sur l’adresse Homelab de sa machine** (`node_exporter_listen_ip`), jamais sur `0.0.0.0`. C’est indispensable sur `lab-1`, qui a une carte sur le réseau Maison.
- **Prometheus sur le NAS**, avec le rôle [prometheus](../../ansible/roles/prometheus/tasks/main.yml) : projet Compose, image `linux/arm64` publiée dans le registry sous `nas/` et fixée par digest, données sur `/srv/appdata/prometheus`, rétention de 90 jours plafonnée à 20 Go.
- **Les cibles sont générées depuis l’inventaire** : toute machine qui déclare `node_exporter_listen_ip` est lue par Prometheus, avec son nom d’inventaire comme label `instance`.
- **Grafana sur le NAS**, avec le rôle [grafana](../../ansible/roles/grafana/tasks/main.yml), sur le même modèle que Prometheus : image `nas/grafana`, données sur `/srv/appdata/grafana`, mot de passe admin dans Vault. Il rejoint le réseau Docker de Prometheus et l’appelle par son nom de conteneur.
- **Grafana est provisionné en code** : la source de données Prometheus et les tableaux de bord sont des fichiers du dépôt, que l’interface ne peut pas modifier. Les tableaux de bord sont construits à la main, panneau par panneau, puis exportés en JSON ([procédure](../exploitation/tableaux-de-bord.md)).
- **Le NAS devient client de son propre registry** : le rôle `registry_client` y est appliqué après le rôle `registry`, avec le compte `nas-reader`.

## Phases

1. node_exporter et Prometheus, sans tableau de bord : lire les cibles et écrire les premières requêtes PromQL dans l’interface de Prometheus.
2. Grafana provisionné en code (source de données et tableaux de bord versionnés), et règles d’alerte visibles dans Prometheus, sans notification.
3. Exporters spécialisés : GPU, SMART du NVMe, conteneurs.
4. Alertmanager et notifications, une fois le moyen de communication choisi.

## Alternatives écartées

- **Paquet `prometheus-node-exporter` de la distribution** : Debian Trixie et Ubuntu 26.04 ne livrent pas la même version, et les noms de métriques changent d’une version à l’autre.
- **node_exporter en conteneur** : il faudrait partager le réseau, les processus et la racine de l’hôte, ce qui annule l’isolation. Sur `lab-1`, il faudrait aussi installer Docker, qui modifie le pare-feu d’une machine dont le rôle est justement de relayer les paquets.
- **Importer le tableau de bord communautaire « Node Exporter Full »** : une centaine de panneaux écrits par d’autres. Le but est d’apprendre le PromQL ; quatre ou cinq panneaux écrits soi-même valent mieux.
- **Grafana appelle Prometheus par l’adresse du NAS** : le trafic sortirait du conteneur pour revenir par le NAT de Docker, et dépendrait de ses règles de pare-feu entre réseaux de projets différents. Le réseau partagé est direct.
- **Prometheus sur `lab-studio`** : machine qui change souvent (GPU, harness, Home Assistant). Le NAS est plus stable, a le NVMe, et l’historique des métriques est de l’état au sens de la [décision 002](002-repartition-des-roles.md).

## Compromis acceptés pour l’instant

- **Prometheus ne voit pas la panne du NAS qui l’héberge.** Les métriques d’avant la panne restent sur le NVMe et se lisent après redémarrage. Un futur Gatus sur `lab-studio` surveillera le NAS de l’extérieur.
- **Aucune authentification** sur node_exporter ni sur Prometheus, comme pour l’API d’Ollama : tout le réseau Homelab peut les lire. L’option `--web.enable-lifecycle` reste désactivée, pour que personne ne puisse arrêter Prometheus par HTTP.
- **`lab-forge` peut être éteinte** : sa cible apparaît alors `down`. Ce n’est pas une panne, et les futures règles d’alerte devront en tenir compte.

## Conséquences

- Une nouvelle machine est surveillée dès qu’elle déclare `node_exporter_listen_ip` et reçoit le rôle.
- Le mot de passe admin de Grafana suit Vault : Grafana ne le lit qu’à la création de sa base, alors le rôle l’essaie à chaque passage et le réinitialise par la CLI de Grafana s’il est refusé.
- Changer de version de node_exporter : modifier `node_exporter_version` et les deux sommes, puis rejouer le rôle sur chaque machine.
- Le [playbook de vérification](../../ansible/playbooks/diagnostics/verifier.yml) contrôle que chaque page `/metrics` répond, que Prometheus lit chaque machine jointe, et que les métriques de `lab-1` restent fermées côté Maison.
