# NovaDar — Voix du Client

Système décisionnel « Voix du Client » : entrepôt PostgreSQL, pipeline ELT
incrémental et testé, analyses OLAP, tableaux de bord, assistant BI
conversationnel (LLM cloud gratuit → Ollama local en repli).

> Documentation de travail dans `docs/` (gitignorée) :
> `01-project-overview.md` · `02-tech-stack-and-architecture.md` · `03-roadmap-and-lots.md`

## Démarrage rapide (Ubuntu + Docker)

```bash
cp .env.example .env        # remplir GROQ_API_KEY / NVIDIA_API_KEY si disponibles
docker compose up -d        # Postgres 16 + pgvector (lot 0)
docker compose --profile lot8 up -d --build   # API classifieur (8001), Streamlit BI+assistant (8501), Airflow (8080)
./reconstruire.sh           # reconstruction complète depuis une base vide (~8 min, vérifié)

python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# Données (si le zip fourni n'est pas déposé dans data/sources/novadar_donnees)
.venv/bin/python outils_pr_generer_data_novadar/generer.py data/sources/novadar_donnees
.venv/bin/python outils_pr_generer_data_novadar/documents.py data/sources/novadar_donnees
```

Vérifications du lot 0 :

```bash
docker compose ps                                    # postgres: healthy
docker exec novadar-postgres psql -U novadar -d novadar -c '\dn'   # raw argent or semantique audit rag
curl -s http://localhost:11434/api/tags              # Ollama local (repli LLM)
```

LLM (cf. `docs/02` §2.1) : Groq → NVIDIA → Ollama local
(`qwen2.5-coder:7b` / `phi4-mini`, déjà présents sur la machine) → extractif.
Les clés API ne vivent que dans `.env` (gitignoré).
