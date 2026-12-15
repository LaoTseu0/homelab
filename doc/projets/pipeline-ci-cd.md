---
id: projets.pipeline-ci-cd
type: explanation
domain: projets
status: proposed
---

# Projet : pipeline CI/CD

## Point de départ dans l’infrastructure actuelle

Le dépôt décrit une administration depuis le PC Windows, avec Ansible exécuté dans Ubuntu sous WSL. Ansible configure les hôtes Linux par SSH et déploie les services Docker Compose. Le NAS Pi 5 héberge des dépôts Git et un registry privé avec des accès distincts pour la publication et le téléchargement des images. La tour `lab-studio` exécute les applications, et `lab-forge` le moteur LLM.

La [procédure de publication](../exploitation/publier-une-image.md) prévoit déjà de publier une image, de relever son digest, de mettre à jour les variables Ansible puis de redéployer. Le digest identifie précisément le contenu de l’image. C’est une bonne base pour automatiser les livraisons et retrouver une version précédente.

Ce document décrit une évolution possible à partir des fichiers du dépôt, sans vérification des machines en fonctionnement. Aucun pipeline CI/CD ni runner n’a été identifié dans ce dépôt. Un serveur Git conserve le code ; il faut lui ajouter un moteur CI/CD pour déclencher et suivre des tâches. Le runner est la machine ou le processus qui les exécute.

## Exemple : mettre à jour une application personnelle

Pour une application dont le code est maîtrisé, le parcours cible pourrait être :

```text
Modification du code et push d’une branche
                    ↓
CI : vérifications du code, tests, construction de contrôle
                    ↓
Relecture puis fusion dans la branche principale
                    ↓
Construction de l’image à publier, adaptée à la cible
                    ↓
Publication dans le registry du NAS et relevé du digest
                    ↓
Mise à jour versionnée de la référence d’image dans Ansible
                    ↓
Validation de la version en environnement de test
                    ↓
Déclenchement manuel du déploiement sur lab-studio
                    ↓
Contrôles applicatifs
```

1. **Vérifier le changement (CI).** Exécuter les tests de l’application, vérifier la configuration Compose et, si les fichiers d’infrastructure changent, la syntaxe Ansible. Un échec bloque la suite. Les tests d’une branche ne doivent pas disposer des secrets de déploiement.
2. **Construire et publier.** Après fusion, construire une image identifiée par le commit, la publier sur le NAS et conserver son digest. Cibler `linux/amd64` pour la tour ; une application destinée au Pi nécessiterait une image compatible avec son architecture. Les outils du runner doivent être sélectionnés par `mise`, comme pour le développement local.
3. **Enregistrer la version à livrer.** Mettre à jour la variable d’image correspondante dans le dépôt d’infrastructure avec le digest publié. Tester puis déployer la même image, sans la reconstruire entre les environnements.
4. **Déployer avec Ansible et Compose.** Après validation, le runner lance le déploiement de l’application concernée. Il faut prévoir une tâche ou un playbook adapté à ce périmètre pour éviter d’exécuter toute la configuration de la tour à chaque livraison. Un seul déploiement doit pouvoir modifier une cible à la fois.
5. **Vérifier le résultat.** Attendre les contrôles de santé et tester une fonction réelle de l’application. Conserver les journaux du pipeline et l’association entre commit, digest et cible déployée.
6. **Prévoir le retour arrière.** Conserver l’ancien digest et sa configuration pour pouvoir les redéployer. Les volumes persistants restent à gérer séparément : une migration de base de données peut nécessiter une procédure spécifique et une sauvegarde restaurable.

Pour un logiciel tiers comme Home Assistant, il n’est généralement pas nécessaire de reconstruire le logiciel : le pipeline peut vérifier une version amont, la recopier dans le registry privé puis valider son déploiement.

## Où exécuter le pipeline ?

Une première étape serait un script reproductible lancé manuellement depuis WSL. Il automatiserait les opérations, mais deviendrait une intégration continue lorsqu’un moteur CI/CD le déclencherait systématiquement sur les changements Git.

La cible pourrait ensuite être une forge avec CI intégrée, ou un moteur CI compatible avec les dépôts Git existants, accompagné d’un runner Linux dans le homelab. Celui-ci aurait accès au Git et au registry du NAS, puis aux hôtes par SSH pour le déploiement. Le placer dans le réseau local éviterait de rendre SSH et le registry publics. Le moteur, le runner et leur emplacement restent à choisir ; Tailscale est une autre possibilité d’accès privé, encore exploratoire ici.

Les secrets de publication, SSH, sudo et Ansible Vault doivent être fournis par un mécanisme non interactif protégé. Le fonctionnement actuel avec saisie de mots de passe demande donc une adaptation. Séparer les droits de test, de publication et de déploiement, et faire confiance au certificat TLS du registry sur le runner. Un runner qui exécute du code non approuvé ne doit pas disposer d’un accès administrateur aux hôtes.

## Les schémas classiques en entreprise

Les entreprises adaptent leurs pipelines à la criticité des applications. Un parcours fréquent est : branche et revue de code, CI, publication d’un artefact versionné, déploiement en recette, tests d’intégration, puis mise en production et supervision.

- **Livraison continue :** la version validée est prête à être déployée, mais la mise en production conserve une validation humaine.
- **Déploiement continu :** la mise en production est automatique après réussite de tous les contrôles.
- **Avec Kubernetes et GitOps :** le pipeline publie l’image et met à jour la version souhaitée dans Git ; un contrôleur, comme Argo CD ou Flux, applique cette configuration au cluster.

Kubernetes et GitOps sont des options d’architecture. Une entreprise peut également livrer ses applications sur des VM avec Ansible et Compose. Les points structurants sont la reproductibilité, les contrôles, les droits d’accès, la traçabilité et la capacité à rétablir le service. Les [environnements de déploiement GitHub](https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments) illustrent les mécanismes de validation, de restriction des branches et de secrets par environnement.

## Comparaison : homelab et besoins professionnels

| Aspect | Homelab documenté aujourd’hui | Cible locale proposée | Pratiques et besoins professionnels courants |
|---|---|---|---|
| Code et changements | Git sur le NAS ; configuration dans ce dépôt | Branches, historique et vérifications avant fusion | Revues de code, branches protégées, responsabilités définies |
| Déclenchement | Commandes lancées depuis WSL | CI sur les changements Git ; déploiement manuel après validation | Déclencheurs et validations adaptés au risque, avec historique |
| Exécution | PC admin comme nœud de contrôle Ansible | Runner Linux avec outils fixés par `mise` | Runners isolés, reproductibles, entretenus et dimensionnés pour les équipes |
| Tests | Pas de tests automatisés ni d’exécution CI identifiés | Tests automatiques et validation des configurations | Tests unitaires, d’intégration et fonctionnels ; contrôles de sécurité selon le contexte |
| Images | Registry privé ; procédure de publication et références par digest | Construction automatisée et lien commit → digest → déploiement | Artefacts conservés, contrôlés et promus entre environnements |
| Environnements | Pas de recette séparée identifiée | Instance de test avec ports, volumes et données distincts | Séparation des environnements, des données et des accès ; recette représentative |
| Déploiement | Playbooks Ansible et Compose | Déploiement ciblé, sérialisé, avec contrôles applicatifs | Automatisation contrôlée ; stratégies limitant les interruptions selon les exigences |
| Secrets et accès | SSH, sudo, Ansible Vault et comptes du registry | Secrets fournis au runner et droits distincts par étape | Identités dédiées, moindre privilège, rotation et audit des accès |
| Exploitation | Métriques dans Prometheus et Grafana, sans règles d’alerte ([décision 004](../decisions/004-metriques.md)) ; retour au digest précédent documenté | Résultat du déploiement, métriques et retour arrière testé | Alertes, suivi des incidents, objectifs de disponibilité et procédures de reprise |
| Sauvegardes | Procédure actuelle et test de restauration encore à définir | Sauvegarder Git, registry et données ; tester la restauration | Rétention et restauration validées selon les pertes et délais acceptables |
| Infrastructure | Ansible pour les hôtes et Compose pour les services | Pipelines adaptés aux fichiers modifiés | Terraform si pertinent pour les ressources ; Ansible pour la configuration ; moteur de déploiement adapté |

Le premier écart à combler est l’automatisation vérifiable de la livraison : tests à chaque changement, image identifiable, déploiement contrôlé et reprise testée. Terraform deviendrait utile pour provisionner des ressources supplémentaires ; Kubernetes répondrait à d’autres besoins de gestion des applications. Aucun des deux n’est un préalable à ce pipeline local.

Références complémentaires : [intégration continue avec GitHub Actions](https://docs.github.com/en/actions/get-started/continuous-integration), [déploiement continu](https://docs.github.com/en/actions/get-started/continuous-deployment), [utilisation de Compose en production](https://docs.docker.com/compose/how-tos/production/).

[Projets](index.md) · [Documentation du homelab](../index.md)
