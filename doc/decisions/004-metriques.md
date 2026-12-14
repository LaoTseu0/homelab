---
id: decisions.004-metriques
type: decision
domain: decisions
status: accepted
---

# 004 — Collecter les métriques avec Prometheus et node_exporter

**Statut :** accepté. La phase 1 est déployée sur les quatre machines depuis le 30 novembre 2026, et Grafana et les métriques des GPU depuis le 1er décembre. Restent les règles d’alerte de la phase 2, le SMART des NVMe de la phase 3, et la phase 4.
**Date :** novembre 2026.

## Contexte

Le [playbook de vérification](../../ansible/playbooks/diagnostics/verifier.yml) dit si le homelab fonctionne au moment où on le lance. Il ne dit pas comment les machines se portent dans le temps : remplissage du NVMe, charge, températures, trafic Internet. Prometheus est l’outil de référence pour ces questions, et la compétence à acquérir est de comprendre son modèle et d’écrire du PromQL.

Les notifications, par téléphone ou par mail, sont reportées : le moyen de communication n’est pas encore choisi.

## Options examinées

- **Paquet `prometheus-node-exporter` de la distribution** : Debian Trixie et Ubuntu 26.04 ne livrent pas la même version, et les noms de métriques changent d’une version à l’autre.
- **node_exporter en conteneur** : il faudrait partager le réseau, les processus et la racine de l’hôte, ce qui annule l’isolation. Sur `lab-1`, il faudrait aussi installer Docker, qui modifie le pare-feu d’une machine dont le rôle est justement de relayer les paquets.
- **Importer le tableau de bord communautaire « Node Exporter Full »** : une centaine de panneaux écrits par d’autres. Le but est d’apprendre le PromQL ; quatre ou cinq panneaux écrits soi-même valent mieux.
- **Grafana appelle Prometheus par l’adresse du NAS** : le trafic sortirait du conteneur pour revenir par le NAT de Docker, et dépendrait de ses règles de pare-feu entre réseaux de projets différents. Le réseau partagé est direct.
- **DCGM exporter de NVIDIA pour les GPU** : outil officiel, mais conçu pour les GPU de datacenter. Sur les cartes GeForce, une partie des mesures manque.
- **Pilote de la puce de capteurs de la carte mère, pour les ventilateurs des tours** : sur `lab-forge`, le pilote `nct6683` du noyau, forcé avec `force=1`, lit bien la pompe, mais il affiche un faux 86 °C sur l’entrée « Thermistor 0 », démenti par le BIOS. Sur `lab-studio`, ni `nct6775` ni aucun autre pilote du noyau ne lit la puce, et `asus_wmi_sensors` est connu pour dérégler les ventilateurs de certaines cartes ASUS quand on l’interroge souvent.
- **liquidctl pour le watercooling H150i de `lab-forge`** : il donnerait la température du liquide, mais ces refroidisseurs peuvent se bloquer si deux programmes les lisent en même temps, et le comportement de la pompe pendant un blocage n’est pas documenté. Le Commander Core XT, qui pilote les ventilateurs du boîtier, est marqué « Broken » par liquidctl.
- **Prometheus sur `lab-studio`** : machine qui change souvent (GPU, harness, Home Assistant). Le NAS est plus stable, a le NVMe, et l’historique des métriques est de l’état au sens de la [décision 002](002-repartition-des-roles.md).

## Choix et motif

- **node_exporter sur les quatre machines**, installé par le rôle [node_exporter](../../ansible/roles/node_exporter/tasks/main.yml) : binaire officiel à version fixée, archive vérifiée par sa somme SHA-256, service systemd sur l’hôte.
- **Chaque node_exporter écoute sur l’adresse Homelab de sa machine** (`node_exporter_listen_ip`), jamais sur `0.0.0.0`. C’est indispensable sur `lab-1`, qui a une carte sur le réseau Maison.
- **Prometheus sur le NAS**, avec le rôle [prometheus](../../ansible/roles/prometheus/tasks/main.yml) : projet Compose, image `linux/arm64` publiée dans le registry sous `nas/` et fixée par digest, données sur `/srv/appdata/prometheus`, rétention limitée en durée et en taille (`prometheus_retention_time`, `prometheus_retention_size`, valeurs dans [Volumes](../architecture/volumes.md#nas)).
- **Les cibles sont générées depuis l’inventaire** : toute machine qui déclare `node_exporter_listen_ip` est lue par Prometheus, avec son nom d’inventaire comme label `instance`.
- **Grafana sur le NAS**, avec le rôle [grafana](../../ansible/roles/grafana/tasks/main.yml), sur le même modèle que Prometheus : image `nas/grafana`, données sur `/srv/appdata/grafana`, mot de passe admin dans Vault. Il rejoint le réseau Docker de Prometheus et l’appelle par son nom de conteneur.
- **Grafana est provisionné en code** : la source de données Prometheus et les tableaux de bord sont des fichiers du dépôt, que l’interface ne peut pas modifier. Les tableaux de bord sont construits à la main, panneau par panneau, puis exportés en JSON ([procédure](../exploitation/tableaux-de-bord.md)).
- **Le NAS devient client de son propre registry** : le rôle `registry_client` y est appliqué après le rôle `registry`, avec le compte `nas-reader`.

## Phases

1. node_exporter et Prometheus, sans tableau de bord : lire les cibles et écrire les premières requêtes PromQL dans l’interface de Prometheus.
2. Grafana provisionné en code (source de données et tableaux de bord versionnés), et règles d’alerte visibles dans Prometheus, sans notification.
3. Exporters spécialisés, dans cet ordre : les GPU des deux tours, puis l’état SMART des trois NVMe. Les conteneurs viendront ensuite. Voir [Phase 3](#phase-3--exporters-spécialisés).
4. Alertmanager et notifications, une fois le moyen de communication choisi.

## Phase 3 : exporters spécialisés

Relevé du 1er décembre 2026 sur les deux tours : ce que node_exporter voit déjà, et ce qu’il ne voit pas.

| Mesure | NAS | `lab-studio` | `lab-forge` |
|---|---|---|---|
| Température du CPU | Oui | Oui (`k10temp`) | Oui (`k10temp`) |
| Température du NVMe | Oui (`nvme`) | Oui (`nvme`) | Oui (`nvme`) |
| GPU : température, puissance, utilisation, mémoire, ventilateur | — | Non (RTX 2060) | Non (RTX 4090) |
| SMART : usure, réserve, erreurs, alerte critique | Non | Non | Non |

- **GPU : nvidia_gpu_exporter** sur les deux tours, avec le rôle [nvidia_gpu_exporter](../../ansible/roles/nvidia_gpu_exporter/tasks/main.yml), port 9835. Il fonctionne sur les cartes grand public et donne aussi la vitesse des ventilateurs des GPU. Depuis sa version 2, il lit le GPU par la bibliothèque NVML du pilote, installé par le rôle [nvidia_gpu](../../ansible/roles/nvidia_gpu/tasks/main.yml), au lieu de lancer `nvidia-smi`. Le compte du service n’a aucun privilège : `/dev/nvidia0` et `/dev/nvidiactl` sont ouverts à tous, et seul root peut modifier un réglage du GPU.
- **Confiance dans nvidia_gpu_exporter**, vérifiée le 1er décembre 2026 : projet de 2021, mainteneur identifié, binaires construits et signés par GitHub Actions avec attestation de provenance et construction reproductible, score OpenSSF Scorecard de 7,9. Points faibles : un seul mainteneur, et des mises à jour de dépendances fusionnées par Renovate sans relecture. La version est donc fixée par sa somme SHA-256, et ne change que par une modification du dépôt.
- **SMART : smartctl_exporter** (prometheus-community) sur les trois machines, le NAS en priorité puisqu’il garde les données. Lire le SMART demande des droits élevés : le but est un compte dédié avec les seules capacités nécessaires plutôt que root, à vérifier avant d’écrire le rôle.
- **Même modèle d’installation que node_exporter** : binaire officiel à version fixée, archive vérifiée par sa somme SHA-256, service systemd, écoute sur l’adresse Homelab seulement, cibles générées depuis l’inventaire, et un test dans le playbook de vérification.
- **Les ventilateurs ne sont pas surveillés.** Sur tout le homelab, un seul ventilateur de tour serait lisible : la pompe du watercooling CPU de `lab-forge`. Une pompe ou un ventilateur en panne se voit en quelques minutes à la hausse de température du composant refroidi, que les règles d’alerte surveilleront.

## Volume écrit sur le NVMe

Relevé du 5 décembre 2026 dans Prometheus, avec des lectures toutes les 5 secondes : 1 146 points écrits par seconde, pour 5 960 séries actives. Le NVMe du NAS reçoit environ 24 ko/s en continu, soit 2 Go par jour : une usure négligeable. Par lecture, le job `node` donne 4 410 points pour les quatre machines, le job `prometheus` 968 et le job `gpu` 373.

Ce qui est retiré parce que personne ne le lit :

| Séries | Où | Pourquoi elles existaient | Réglage |
|---|---|---|---|
| `node_network_*` des interfaces `veth…`, `br-…`, `docker0` | Machines avec Docker | Une interface par conteneur, recréée à chaque redémarrage | `node_exporter_netdev_exclude` |
| `node_scrape_collector_*` | Toutes | node_exporter qui mesure ses propres collecteurs | `metric_relabel_configs` du job `node` |
| `node_softnet_*`, `node_schedstat_*` | Toutes | Statistiques internes du noyau, par cœur | `node_exporter_disabled_collectors` |
| `node_nfs_*`, `node_nfsd_*` | NAS, `lab-1` | Aucun partage NFS dans le homelab | `node_exporter_disabled_collectors` |
| `node_cpufreq_*`, `node_thermal_zone_*` | Toutes | Fréquence par cœur, et températures déjà lues par `hwmon` | `node_exporter_disabled_collectors` |
| `node_cpu_guest_seconds_total` | Toutes | Temps CPU des machines virtuelles : il n’y en a pas | `node_exporter_cpu_guest` |
| Systèmes de fichiers virtuels (`overlay`, `tmpfs`, `squashfs`…) | Toutes | Un point de montage par conteneur | `node_exporter_fs_types_exclude` |

Le job `prometheus` passe aussi à une lecture toutes les 30 secondes (`prometheus_self_scrape_interval`) : ce sont ses propres métriques, qui évoluent lentement.

**Les logs des conteneurs** tournent désormais, avec une taille et un nombre de fichiers limités par conteneur ([Volumes](../architecture/volumes.md#protection-des-services)). Avant, Docker les gardait sans limite. Le redémarrage de Docker qui l’applique redémarre aussi les conteneurs.

**Reste à regarder :** la carte microSD du NAS reçoit environ 10 ko/s en continu, soit 0,85 Go par jour, ce qui compte davantage pour une carte que pour un NVMe. `sudo iotop -aoP` sur le NAS dira quel processus écrit (journald, apt, ou autre).

## Compromis acceptés pour l’instant

- **Prometheus ne voit pas la panne du NAS qui l’héberge.** Les métriques d’avant la panne restent sur le NVMe et se lisent après redémarrage. Un futur Gatus sur `lab-studio` surveillera le NAS de l’extérieur.
- **Aucune authentification** sur node_exporter ni sur Prometheus, comme pour l’API d’Ollama : tout le réseau Homelab peut les lire. L’option `--web.enable-lifecycle` reste désactivée, pour que personne ne puisse arrêter Prometheus par HTTP.
- **Grafana lisible sans connexion**, avec le rôle Viewer (`grafana_anonymous_enabled`), pour l’[écran du NAS](../exploitation/ecran-du-nas.md), qui n’a pas d’identifiants. Un visiteur lit les tableaux de bord, mais ne peut ni les modifier, ni utiliser Explore, ni administrer Grafana. Par les tableaux de bord, il peut aussi interroger Prometheus : rien de plus n’est exposé, puisque l’API de Prometheus est déjà ouverte sur le même réseau. Grafana n’est publié que sur l’adresse Homelab, jamais côté Bbox. La modification des tableaux de bord et l’administration demandent toujours le compte `admin`.
- **`lab-forge` peut être éteinte** : sa cible apparaît alors `down`. Ce n’est pas une panne, et les futures règles d’alerte devront en tenir compte.

## Conséquences

- Une nouvelle machine est surveillée dès qu’elle déclare `node_exporter_listen_ip` et reçoit le rôle.
- Le mot de passe admin de Grafana suit Vault : Grafana ne le lit qu’à la création de sa base, alors le rôle l’essaie à chaque passage et le réinitialise par la CLI de Grafana s’il est refusé.
- Changer de version de node_exporter : modifier `node_exporter_version` et les deux sommes, puis rejouer le rôle sur chaque machine.
- Changer de version de nvidia_gpu_exporter : modifier `nvidia_gpu_exporter_version` et sa somme, relue dans `checksums.txt` de la release, puis rejouer le rôle sur les deux tours.
- Après une mise à jour du pilote NVIDIA, redémarrer la tour : tant que l’ancien module du noyau est chargé, NVML répond « Driver/library version mismatch », pour l’exporter comme pour `nvidia-smi`.
- Le [playbook de vérification](../../ansible/playbooks/diagnostics/verifier.yml) contrôle que chaque page `/metrics` répond, que chaque exporter GPU lit sa carte, que Prometheus lit chaque machine et chaque GPU joints, et que les métriques de `lab-1` restent fermées côté Maison.

**Pour vérifier** — `ansible/roles/node_exporter/tasks/main.yml`, `ansible/roles/prometheus/tasks/main.yml`, `ansible/roles/grafana/tasks/main.yml`, `ansible/roles/nvidia_gpu_exporter/tasks/main.yml`.

[Décisions](index.md) · [Documentation du homelab](../index.md)
