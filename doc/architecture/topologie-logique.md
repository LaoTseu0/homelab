---
id: architecture.topologie-logique
type: explanation
domain: architecture
status: current
---

# Topologie logique

## Réseaux et accès

Les échanges sont répartis en trois schémas, un par usage, pour que les liens ne se croisent pas.

### Sortie vers Internet et relais SMB

```mermaid
flowchart LR
	subgraph homelab["homelab"]
    lab["PC admin · NAS · lab-studio · lab-forge · clients Wi-Fi"]
	end

    subgraph passerelle["Passerelle · lab-rpi4-1"]
        routage["NetworkManager<br/>NAT IPv4<br/>relais DNS<br/>DHCP homelab"]
        proxy["HAProxy · relais SMB"]
    end

    subgraph maison["Réseau Maison"]
        bbox["Bbox · passerelle et DHCP maison"]
        phones["Téléphones autorisés"]
    end

    internet["Internet"]

    homelab -->|"Accès Internet et DNS"| routage
    routage --> bbox
    bbox --> internet
    phones -->|"SMB"| proxy
    proxy -->|"SMB · après filtrage IP"| homelab
```

### Administration depuis le PC admin

```mermaid
flowchart LR
    admin["PC admin · Windows et WSL"]
    pi4["Pi 4 · lab-rpi4-1"]
    nas["NAS · Pi 5"]
    studio["lab-studio"]
    forge["lab-forge"]

    admin -->|"SSH Ansible"| pi4
    admin -->|"SSH Ansible et SMB direct"| nas
    admin -->|"SSH Ansible et interfaces web"| studio
    admin -->|"SSH Ansible et API LLM"| forge
```

### Services du NAS : registry, Git et métriques

```mermaid
flowchart LR
    studio["lab-studio"]
    forge["lab-forge"]
	pi4["Pi 4 · lab-rpi4-1"]

    subgraph nas["NAS · Pi 5"]
        registry["Registry · TLS"]
        git["Git sur SSH"]
        prom["Prometheus"]
    end

    studio -->|"Pull d’images"| registry
    forge -->|"Pull d’images"| registry
    studio -->|"Git"| git
    prom -.->|"9100, 9835"| studio
    prom -.->|"9100, 9835, 8080"| forge
    prom -.->|"9100"| pi4
```

Le Pi 4 fournit aussi le DHCP du Homelab. Pour le SMB relayé, HAProxy vérifie l’adresse source et Samba vérifie ensuite le compte et les droits du partage. Le registry du NAS dispose d’un point d’accès de publication et d’un point d’accès de lecture. Tous deux utilisent le même stockage d’images. Le NAS télécharge aussi les images de Prometheus et de Grafana depuis son propre registry. Prometheus, sur le NAS, lit les métriques des quatre machines : node_exporter (9100) partout, les GPU (9835) sur les deux tours et llama-server (8080) sur `lab-forge`.

## Chaîne vocale

```mermaid
flowchart LR
    sat["Satellite vocal · ESPHome"]

    subgraph studio["lab-studio"]
        ha["Home Assistant"]
        agent["Agent vocal · intégration personnalisée"]
        voix["Voix llama · intégration personnalisée"]
        whisper["Whisper"]
        piper["Piper"]
        parakeet["Parakeet · CPU"]
        tts["llama-server · Qwen3-TTS · RTX 2060"]
    end

    llama["llama-server · lab-forge"]

    ha -->|"API ESPHome · 6053"| sat
    sat -->|"Audio de la réponse · HTTP 8123"| ha
    ha -->|"Wyoming · transcription"| whisper
    ha -->|"Wyoming · synthèse vocale"| piper
    ha -.->|"Wyoming · transcription · essai"| parakeet
    ha --> agent
    agent -->|"/v1/chat/completions · 8080"| llama
    ha -.-> voix
    voix -.->|"/tts · 8080 · essai"| tts
```

Les flèches indiquent quel composant initie chaque échange. Le satellite détecte lui-même le mot d’activation : openWakeWord, encore déployé sur `lab-studio`, ne sert plus. L’agent vocal tourne dans Home Assistant ; il est décrit dans [Parcours des requêtes](parcours-des-requetes.md#3-requête-vocale). Les flèches pointillées sont l’assistant d’essai de la [décision 009](../decisions/009-chaine-audio-de-la-2060.md) : Parakeet et Voix llama, à la place de Whisper et Piper. Ollama est arrêté depuis cette décision.

Les sous-réseaux, les adresses IP et les ports sont détaillés dans [Réseau](reseau.md).

**Pour vérifier** — `ansible/roles/haproxy/templates/haproxy-samba.cfg.j2`, `ansible/roles/home_assistant/templates/compose.yml.j2`, `ansible/roles/home_assistant/files/custom_components/agent_vocal/conversation.py`, `ansible/roles/prometheus/templates/prometheus.yml.j2`.

[Architecture](index.md) · [Documentation du homelab](../index.md)
