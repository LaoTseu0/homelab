# Architecture

Comment le homelab est construit : équipements, réseaux, services, données et trajet des requêtes. Chaque page décrit la configuration du dépôt et indique la date des relevés faits sur les machines.

## Où chercher ?

| Question | Page | À comparer avec |
| --- | --- | --- |
| Quels équipements, et comment sont-ils branchés en Ethernet, Wi-Fi et USB ? | [Topologie physique](topologie-physique.md) | Relevés datés de [Machines](machines.md) |
| Quels sous-réseaux, et quels services échangent entre eux ? | [Topologie logique](topologie-logique.md) | Configuration des services concernés |
| Quel matériel et quel système, et quels relevés restent à compléter ? | [Machines](machines.md) | `ansible/inventory.yml`, `ansible/playbooks/diagnostics/inventorier.yml` |
| Quelle adresse, quel nom DNS, quel port, quel accès Samba ? | [Réseau](reseau.md) | `ansible/group_vars/all/main.yml`, `ansible/host_vars/lab-1.yml` |
| Quels services tournent sur chaque machine ? | [Services](services.md) | Playbook de la machine dans `ansible/playbooks/` |
| Où sont les données persistantes, et comment `/srv` est-il monté ? | [Volumes](volumes.md) | Rôles `data_disk`, `docker` et rôle du service |
| Quel chemin suit une requête texte ou vocale jusqu’au modèle ? | [Parcours des requêtes](parcours-des-requetes.md) | [Décision 002](../decisions/002-repartition-des-roles.md) |

Les raisons de la répartition des rôles entre les machines sont dans la [décision 002](../decisions/002-repartition-des-roles.md).

[Documentation du homelab](../index.md)
