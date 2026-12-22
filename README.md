# Devaz Knowledge Sync

Agent local et manuel qui synchronise les informations des projets 2tbug vers Devaz Knowledge. Il ajoute des synthèses datées sans remplacer les notes existantes.

## Prérequis

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- Une clé API Mistral dans `MISTRAL_API_KEY`, avec le scope `Private and shared connectors`
- Les connecteurs `2tbug_e04f` et `devaz_knowledge_1eb9` connectés dans Mistral Studio

## Installation

```bash
uv sync
```

Ne partage jamais ta clé API dans Git ou dans une conversation.
