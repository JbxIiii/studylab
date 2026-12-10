# STUDYLAB L1

Application web personnelle de révision universitaire : une bibliothèque documentaire fiable qui importe, extrait, classe et exploite les ressources de cours existantes, sans jamais inventer de contenu.

L'architecture complète (modèle de données, import, API, doublons, IA, plan et risques) est décrite dans le dossier d'architecture « STUDYLAB L1 — Dossier d'architecture ».

## État d'avancement

| Phase | Contenu | État |
|---|---|---|
| 0 | Socle : API, base et migrations, worker, navigation | **Terminée** |
| 1 | Import et bibliothèque | **Terminée** |
| 2 | Extraction (PDF, DOCX, HTML, TXT, Markdown) | À venir |
| 3 | Revue humaine et doublons | À venir |
| 4 | Référentiel et classement | À venir |
| 5 | Cours, exercices et complétude | À venir |
| 6 | Assistant IA (Claude, ChatGPT) | À venir |
| 7 | Progression et tableau de bord | À venir |
| 8 | Consolidation (OCR, sauvegardes, PostgreSQL) | À venir |

## Importer ses documents (phase 1)

Écran **Importer** : glisse des fichiers ou un dossier entier (par exemple ton dossier `S2`), ou utilise « Choisir un dossier ». Formats acceptés : PDF, Word (.docx), HTML, Markdown et texte.

- Chaque fichier est identifié par son empreinte SHA-256 : un fichier déjà importé est signalé « Déjà présent » et n'est jamais stocké une seconde fois.
- L'original est conservé intact, en lecture seule, dans `data/originals/`. Le chemin du dossier d'origine est gardé comme provenance.
- Sont refusés, avec la raison : fichiers vides, formats non pris en charge, anciens .doc, extension trompeuse, archives suspectes. Un PDF protégé par mot de passe est accepté et signalé.
- **Bibliothèque** : recherche, filtres, et pour chaque document une fiche avec aperçu (PDF page par page, Markdown avec formules et tableaux, texte, Word et HTML isolés et sans scripts), métadonnées modifiables et archivage réversible.

Les documents exportés depuis Claude Docs s'importent au format Markdown (menu ⋯ > Exporter > Markdown).

## Prérequis

- **Python 3.11** ou plus récent
- **Node.js 22.12** ou plus récent (version LTS conseillée)
- Facultatif dès maintenant, nécessaires plus tard : **Pandoc** (phase 2, conversion des DOCX) et **Tesseract** avec la langue française (phase 8, OCR)

## Installation

Depuis le dossier du projet :

```bash
python scripts/setup.py
```

Le script crée l'environnement Python `.venv`, installe le backend et le frontend, et copie `.env.example` en `.env`.

## Lancement

```bash
python scripts/dev.py
```

Une seule commande met la base à jour puis lance l'API, le worker et le frontend :

- application : http://127.0.0.1:5173
- documentation interactive de l'API : http://127.0.0.1:8000/docs

`Ctrl+C` arrête les trois programmes. Tout reste sur ta machine : l'API n'écoute que sur 127.0.0.1.

## Données

Tout ce qui t'appartient vit dans `data/` (exclu de Git) : la base SQLite `studylab.db`, puis, à partir de la phase 1, les originaux rangés sous leur empreinte SHA-256. Pour sauvegarder, copie ce dossier (par exemple sur le SSD externe) pendant que l'application est arrêtée.

Pour le placer ailleurs, renseigne `STUDYLAB_DATA_DIR` dans `.env`.

## Clés API

Les clés Claude (`ANTHROPIC_API_KEY`) et ChatGPT (`OPENAI_API_KEY`) se placent dans `.env`. Seul le backend les lit : elles ne sont jamais envoyées au navigateur, jamais renvoyées par l'API et masquées dans les journaux. Elles serviront à partir de la phase 6.

## Tests et qualité

```bash
# Backend (depuis backend/, avec l'environnement .venv activé)
ruff check . && ruff format --check . && mypy app && pytest

# Frontend (depuis frontend/)
npm run lint && npm run typecheck && npm test && npm run build
```

Les tests backend tournent par défaut sur une base SQLite temporaire. Pour les lancer sur PostgreSQL :

```bash
STUDYLAB_TEST_DATABASE_URL=postgresql+psycopg://studylab:motdepasse@127.0.0.1:5432/studylab pytest
```

L'intégration continue (`.github/workflows/ci.yml`) exécute tout cela sur SQLite et sur PostgreSQL 16 à chaque envoi.

## PostgreSQL

L'application fonctionne sur SQLite par défaut. Pour utiliser PostgreSQL, installe le pilote (`pip install -e "backend[postgres]"`) et renseigne `STUDYLAB_DATABASE_URL` dans `.env`. Les mêmes migrations Alembic servent aux deux bases.

## Organisation du dépôt

```text
backend/
  app/
    api/v1/     routes FastAPI (préfixe /api/v1, erreurs au format problem+json)
    core/       configuration (.env) et journalisation avec masquage des secrets
    db/         moteur, sessions, types portables SQLite/PostgreSQL, migrations
    models/     modèles SQLAlchemy : originaux, extraction, référentiel, journal
    jobs/       file de tâches en base et worker
    services/   détection des formats, import et dédoublonnage, documents, aperçus
    storage/    originaux immuables rangés sous leur empreinte SHA-256
    …           extraction, profils, doublons, recherche, IA : phases suivantes
  migrations/   migrations Alembic
  tests/
frontend/
  src/
    app/        routes, mise en page, navigation latérale
    features/   un dossier par écran
    components/ composants partagés
    api/        client de l'API
scripts/        installation et lancement
data/           tes données (hors Git)
```

## Règles de fiabilité appliquées dans le code

- Un fichier original n'est jamais modifié ; la base refuse de supprimer un original encore utilisé.
- Une extraction n'est jamais écrasée : on en crée une nouvelle, une seule est « courante » par document (contrainte en base).
- Les corrections humaines sont stockées à part du texte extrait.
- Les valeurs d'état sont vérifiées par la base elle-même (contraintes CHECK).
- Les dates sont toujours en UTC, avec fuseau.
- Le schéma produit par les migrations est vérifié identique aux modèles, sur SQLite et PostgreSQL.
