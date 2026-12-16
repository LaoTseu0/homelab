---
id: architecture.topologie-logique
type: explanation
domain: architecture
status: current
---

# Topologie logique

## Réseaux et accès

```mermaid
flowchart TD
    internet["Internet"]

    subgraph maison["Réseau Maison"]
        bbox["Bbox · passerelle et DHCP"]
        phones["Téléphones autorisés"]
    end

    subgraph passerelle["Pi 4 · lab-rpi4-1"]
        routage["NetworkManager · NAT IPv4 et relais DNS"]
        proxy["HAProxy · relais SMB"]
    end

    subgraph lab["Réseau Homelab"]
        admin["PC admin · Windows et WSL"]
        nas["NAS · Pi 5"]
        studio["lab-studio"]
        forge["lab-forge"]
        wifi["Clients Wi-Fi · via le point d’accès"]
    end

    admin -->|"Accès Internet et DNS"| routage
    nas -->|"Accès Internet et DNS"| routage
    studio -->|"Accès Internet et DNS"| routage
    forge -->|"Accès Internet et DNS"| routage
    wifi -->|"Accès Internet et DNS"| routage
    routage --> bbox
    bbox --> internet
    phones -->|"SMB"| proxy
    proxy -->|"SMB · après filtrage IP"| nas
    admin -->|"SSH Ansible et SMB direct"| nas
    admin -->|"SSH Ansible"| passerelle
    admin -->|"SSH Ansible et interfaces web"| studio
    admin -->|"SSH Ansible et API LLM"| forge
    studio -->|"Git sur SSH et pull du registry en TLS"| nas
    forge -->|"Pull du registry en TLS"| nas
    nas -->|"Prometheus · métriques 9100, 9835"| studio
    nas -->|"Prometheus · métriques 9100, 9835, 8080"| forge
    nas -->|"Prometheus · métriques 9100"| passerelle
```

Le Pi 4 fournit aussi le DHCP du Homelab. Pour le SMB relayé, HAProxy vérifie l’adresse source et Samba vérifie ensuite le compte et les droits du partage. Le registry du NAS dispose d’un point d’accès de publication et d’un point d’accès de lecture. Tous deux utilisent le même stockage d’images. Le NAS télécharge aussi les images de Prometheus et de Grafana depuis son propre registry. Prometheus, sur le NAS, lit les métriques des quatre machines : node_exporter (9100) partout, les GPU (9835) sur les deux tours et llama-server (8080) sur `lab-forge`.

## Chaîne vocale

```mermaid
flowchart LR
    sat["Satellite vocal · ESPHome"]

    subgraph studio["lab-studio"]
        ha["Home Assistant"]
        agent["Agent vocal · intégration personnalisée"]
        whisper["Whisper"]
        piper["Piper"]
        ollama["Ollama"]
    end

    llama["llama-server · lab-forge"]

    ha -->|"API ESPHome · 6053"| sat
    sat -->|"Audio de la réponse · HTTP 8123"| ha
    ha -->|"Wyoming · transcription"| whisper
    ha -->|"Wyoming · synthèse vocale"| piper
    ha --> agent
    agent -->|"/v1/chat/completions · 8080"| llama
    ha -.->|"Autres assistants · API Ollama"| ollama
```

Les flèches indiquent quel composant initie chaque échange. Le satellite détecte lui-même le mot d’activation : openWakeWord, encore déployé sur `lab-studio`, ne sert plus. L’agent vocal tourne dans Home Assistant ; il est décrit dans [Parcours des requêtes](parcours-des-requetes.md#3-requête-vocale). Ollama reste disponible pour d’autres assistants de Home Assistant.

Les sous-réseaux, les adresses IP et les ports sont détaillés dans [Réseau](reseau.md).

**Pour vérifier** — `ansible/roles/haproxy/templates/haproxy-samba.cfg.j2`, `ansible/roles/home_assistant/templates/compose.yml.j2`, `ansible/roles/home_assistant/files/custom_components/agent_vocal/conversation.py`, `ansible/roles/prometheus/templates/prometheus.yml.j2`.

[Architecture](index.md) · [Documentation du homelab](../index.md)
