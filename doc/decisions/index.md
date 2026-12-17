# Décisions

Les choix techniques durables du homelab, une fiche par choix, avec son contexte, les options écartées et les compromis acceptés. Le numéro reste attaché à la décision. Une décision remplacée reste en place, avec un lien vers celle qui la remplace.

## Où chercher ?

| N° | Décision | Statut actuel | Date | Liens avec les autres décisions |
| --- | --- | --- | --- | --- |
| 001 | [Découper les rôles Ansible par fonction](001-decoupage-des-roles.md) | Accepté, déployé le 22 novembre 2026 | Novembre 2026 | Remplacée en partie par la 003 : rangement des playbooks et refus d’`ansible.cfg` |
| 002 | [Répartir les rôles entre l’état, l’orchestration et le calcul](002-repartition-des-roles.md) | Expérimental, à réévaluer après les premiers essais | Novembre 2026 | Le moteur de `lab-forge` est précisé par la 006 |
| 003 | [Ranger les playbooks et charger ansible.cfg](003-ranger-les-playbooks.md) | Accepté | Novembre 2026 | Remplace en partie la 001 |
| 004 | [Collecter les métriques avec Prometheus et node_exporter](004-metriques.md) | Accepté. Phase 1, Grafana et GPU déployés ; phases 2 à 4 restantes | Novembre 2026 | — |
| 005 | [Donner un Wi-Fi au réseau Homelab](005-wifi-du-homelab.md) | Expérimental, validé le 2 décembre 2026 ; isolation des clients à décider | Décembre 2026 | — |
| 006 | [Servir les modèles de `lab-forge` avec llama.cpp](006-moteur-llm-de-lab-forge.md) | Expérimental, déployé le 5 décembre 2026 ; modèle à réévaluer au terme du plan de mesure | Décembre 2026 | Précise la 002 |
| 007 | [Relier la voix au modèle par un agent de conversation maison](007-agent-vocal.md) | Expérimental, écrit le 16 décembre 2026 ; à réévaluer avec le harness | Décembre 2026 | S’appuie sur la 006 ; étape vers la piste du projet assistant vocal |
| 008 | [Donner à l’assistant la voix SIWIS](008-voix-de-synthese.md) | Expérimental, décidé le 17 décembre 2026 ; extrait `siwis-reference-01` retenu | Décembre 2026 | Change l’usage de la 2060 prévu par le projet IA locale ; mise en œuvre par la 009 |
| 009 | [Faire la voix de lab-studio avec Parakeet, Qwen3-TTS dans llama.cpp et une intégration maison](009-chaine-audio-de-la-2060.md) | Expérimental, écrit et déployé le 17 décembre 2026, en essai à côté de Whisper et Piper | Décembre 2026 | Met en œuvre la 008 ; réutilise le moteur de la 006 et le mécanisme de la 007 |

Le statut détaillé, avec ses conditions de réexamen, est en tête de chaque fiche. « Expérimental » désigne un choix déployé mais réévalué après mesure.

[Documentation du homelab](../index.md)
