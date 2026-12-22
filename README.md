# Devaz Knowledge Sync

Agent local et manuel qui synchronise les informations des neuf projets 2tbug vers Devaz Knowledge. Il ajoute des synthèses datées sans remplacer les notes existantes et sans modifier 2tbug.

## Prérequis

- Python 3.12 et [uv](https://docs.astral.sh/uv/)
- Une clé API Mistral dans `MISTRAL_API_KEY`, avec le scope `Private and shared connectors`
- Les connecteurs `2tbug_e04f` et `devaz_knowledge_1eb9` connectés dans Mistral Studio
- Le connecteur 2tbug rafraîchi pour exposer `list_notifications` — 23 outils attendus

Ne partage jamais ta clé API dans Git ou dans une conversation.

## Installation

```bash
uv sync
```

## Utilisation

Premier run limité à 2T Bug :

```bash
uv run devaz-knowledge-sync --project 2TB
```

Run sur les neuf projets, après vérification du premier :

```bash
uv run devaz-knowledge-sync
```

Mode interactif :

```bash
mistral agents chat
```

Puis demande `Synchronise 2tbug`, ou `Synchronise uniquement 2TB` pour limiter le run.

## Mapping des notes

| Projet 2tbug | Note Devaz Knowledge |
| --- | --- |
| 2TB — 2T Bug | `projets/2t-bug/2tbug-synthese` |
| 2TBU — 2T Budget | `projets/2t-budget/2tbug-synthese` |
| TALT — 2T Alternance | `projets/2t-alternance/2tbug-synthese` |
| 2TPO — 2T Post | `projets/2t-post/2tbug-synthese` |
| 2TT — 2T Transport | `projets/2t-transport/2tbug-synthese` |
| MINI — MinimalistLauncher | `projets/minimalist-launcher/2tbug-synthese` |
| PROJ — 2T Design | `projets/2t-design/2tbug-synthese` |
| 2TC — 2T Chantier | `projets/2t-chantier/2tbug-synthese` |
| AIIHU — AIIHUB | `projets/aiihub/2tbug-synthese` |

`read_note` utilise le chemin avec `.md` ; `append_note` utilise le chemin sans extension.

## Sécurité d'écriture

Le guardrail `SyncGuardrail` refuse tout outil hors liste. Il impose notamment :

- une lecture `read_note` fraîche sur le même chemin avant chaque `append_note` ;
- un chemin appartenant au mapping des neuf projets ;
- exactement un marqueur UUID de run dans le contenu ;
- l'absence de ce marqueur dans la note lue, pour bloquer les doublons ;
- un titre `#` pour une nouvelle note et une section `## Synchronisation 2tbug` pour un ajout ;
- une nouvelle lecture après chaque tentative d'ajout, y compris après une erreur ambiguë.

`write_note`, `reindex`, les suppressions et tous les outils d'écriture 2tbug sont refusés. Lance un seul run à la fois.

## Limites

- `list_tickets` renvoie au maximum 200 cartes par appel sans pagination. L'agent partitionne par statut ou colonne et signale toute lecture potentiellement tronquée.
- Une erreur de lecture autre qu'une absence explicite de note bloque l'ajout.
- Cette version est locale et manuelle : pas de schedule, de trigger ou de déploiement managé.
- Les connecteurs et Agents SDK sont en public preview.

## Vérifications

```bash
uv run pytest
uv run ruff check .
uv run mypy
```
