---
id: decisions.007-agent-vocal
type: decision
domain: decisions
status: accepted
---

# 007 — Relier la voix au modèle par un agent de conversation maison

**Statut :** expérimental. Écrit le 16 décembre 2026 ; premier déploiement à faire. À réévaluer quand le harness existera.
**Date :** décembre 2026.

## Contexte

- Le satellite vocal est sous ESPHome depuis le 16 décembre 2026. Home Assistant reçoit son audio, le fait transcrire par Whisper, passe le texte à un **agent de conversation**, puis fait lire la réponse par Piper. L’agent est le seul maillon qui décide de ce que reçoit le modèle.
- Le modèle visé est Qwen4-35B-A3B, servi par llama-server sur `lab-forge` avec l’API compatible OpenAI ([décision 006](006-moteur-llm-de-lab-forge.md)).
- Home Assistant 2026.7.1 n’a pas d’agent capable de l’appeler tel quel :
  - l’intégration **Ollama** parle l’API d’Ollama (`/api/chat`), que llama-server ne fournit pas (404) ;
  - l’intégration **OpenAI** n’a pas de champ d’URL : elle vise api.openai.com.
- La bibliothèque `openai` de Home Assistant lit la variable `OPENAI_BASE_URL`. Ajoutée au conteneur, elle redirige l’intégration OpenAI vers llama-server. L’essai du 16 décembre a montré trois problèmes :
  - Home Assistant ajoute à chaque requête ses instructions, la liste des entités exposées et la définition de ses outils : environ 3 400 tokens avant la phrase prononcée ;
  - l’intégration utilise l’API Responses ; llama-server refuse une partie de ses requêtes (`400 item['content'] is not an array`) ;
  - la réflexion du modèle reste active : jusqu’à 500 tokens, près de 3 secondes, avant la réponse.
- L’administrateur veut maîtriser tout ce que reçoit le modèle.

## Options examinées

- **L’intégration OpenAI redirigée par `OPENAI_BASE_URL`, en coupant le contrôle de Home Assistant** : la requête s’allège, mais Home Assistant garde la main sur ce qu’il ajoute, et l’API Responses continue de provoquer des erreurs 400.
- **Une intégration communautaire installée par HACS**, comme Extended OpenAI Conversation : elle accepte une URL, mais ajoute du code tiers et un gestionnaire de mises à jour au conteneur `privileged`, et garde sa propre construction du prompt.
- **Modifier le code de Home Assistant dans le conteneur ou dans une image dérivée** : perdu à chaque recréation du conteneur, ou à refaire à chaque mise à jour de Home Assistant.
- **Démarrer Ollama sur `lab-forge` à la place de llama-server** : contraire à la [décision 006](006-moteur-llm-de-lab-forge.md).
- **Faire recevoir la voix par le harness**, sans Home Assistant : c’est la piste retenue par le [projet assistant vocal](../projets/assistant-vocal.md), mais le harness n’existe pas encore.

## Choix et motif

- **Une intégration personnalisée, `agent_vocal`, versionnée dans le dépôt** sous `ansible/roles/home_assistant/files/custom_components/`. Le rôle `home_assistant` la copie dans `/srv/homeassistant/custom_components/` quand elle figure dans `home_assistant_custom_components`, et redémarre Home Assistant si le code a changé.
- **Elle n’envoie au modèle que le strict nécessaire**, sur `/v1/chat/completions` : le prompt système réglé dans l’intégration, les derniers échanges de la conversation en cours (3 par défaut), puis la phrase reconnue. Ni outils, ni entités, ni instructions de Home Assistant.
- **La réflexion est coupée par requête** (`chat_template_kwargs: {"enable_thinking": false}`), réglable dans l’intégration. Mesuré le 16 décembre : 8 tokens en 36 ms au lieu de 39 tokens en 178 ms pour une réponse d’une phrase.
- **La requête et la réponse brutes sont ajoutées à la trace** de Home Assistant, visible dans le Débogage de l’assistant.
- **L’agent est le point de branchement du harness.** Quand le harness existera, l’agent l’appellera à la place de llama-server, sans changer le reste de la chaîne vocale.

## Compromis acceptés pour l’instant

- **Pas de domotique par le modèle.** L’agent n’a pas d’outils. Une commande domotique n’aboutit que si l’assistant traite d’abord les phrases reconnues par Home Assistant.
- **Pas de streaming.** La réponse entière arrive avant que Piper commence à parler.
- **Du code maison dans un conteneur `privileged`**, à maintenir quand l’API de conversation de Home Assistant change. Il a été écrit et testé contre Home Assistant 2026.7.1.
- **La configuration de l’agent (URL, modèle, prompt) est saisie dans l’interface** et vit dans `.storage`, hors d’Ansible ([Configuration de Home Assistant](../exploitation/configuration-home-assistant.md)).
- **Sans `lab-forge`, l’agent répond « Le modèle ne répond pas. »** Le repli sur Ollama de la 2060 se fait en choisissant un autre assistant sur le satellite.

## Conséquences

- Le rôle `home_assistant` reçoit la variable `home_assistant_custom_components`, `[agent_vocal]` sur `lab-studio`.
- La variable `home_assistant_openai_base_url`, ajoutée pour l’essai de l’intégration OpenAI, reste en place ; son retrait est à décider.
- Le [parcours vocal](../architecture/parcours-des-requetes.md#3-requête-vocale), les [services](../architecture/services.md), les [volumes](../architecture/volumes.md) et le [réseau](../architecture/reseau.md) décrivent l’agent.

**Pour vérifier** — `ansible/roles/home_assistant/files/custom_components/agent_vocal/conversation.py`, `ansible/roles/home_assistant/tasks/main.yml`, `ansible/host_vars/lab-studio.yml`.

[Décisions](index.md) · [Documentation du homelab](../index.md)
