# Agent de Supervision IT

Agent LLM de surveillance et reporting automatique des services Hadoop en production (HIVE, HBASE, YARN, RANGER, IMPALA).

## Fonctionnalités

- Vérification de l'état de santé des services en langage naturel
- Rapport structuré OK/KO avec horodatage
- API REST exposée via FastAPI
- Dashboard de monitoring temps réel avec KPIs et calcul du ROI
- Historique des checks enregistré dans SQLite et dans les logs

## Stack technique

- **LLM** : GPT-4o (OpenAI) avec tool calling
- **API** : FastAPI + Uvicorn
- **Base de données** : SQLite
- **Déploiement** : Docker
- **Tests** : Pytest

## Installation

```bash
pip install -r requirements.txt
```

Créer un fichier `.env` à la racine :

```
OPENAI_API_KEY=sk-...
```

## Lancement

**Mode CLI :**
```bash
python main.py
```

**Mode API :**
```bash
uvicorn api:app --reload
```

## Endpoints

| Méthode | Route | Description |
|---------|-------|-------------|
| GET | `/health` | Vérifie que l'API tourne |
| POST | `/ask` | Interroge l'agent en langage naturel |
| GET | `/metrics` | Dashboard KPIs et ROI |

**Exemple :**
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "Vérifie la santé de tous les services"}'
```

## Tests

```bash
pytest test/ -v
```

## Structure du projet

```
├── main.py          # Boucle agent + tool calling
├── api.py           # FastAPI (REST + dashboard)
├── monitoring.py    # KPIs temps réel
├── tools/
│   ├── check_health.py  # Vérification des services
│   ├── query_db.py      # Requêtes base de données
│   ├── database.py      # SQLite + seed des services
│   └── config.py        # System prompt
├── logs/            # Historique des checks
├── services.db      # Base SQLite
├── Dockerfile
└── requirements.txt
```

## Services supervisés

| Service | Description | Composants |
|---------|-------------|------------|
| HIVE | Moteur de requêtes SQL sur Hadoop | HiveServer2, Metastore |
| HBASE | Base de données NoSQL distribuée | HMaster, RegionServers |
| YARN | Gestionnaire de ressources du cluster | ResourceManager, NodeManagers |
| RANGER | Gestion des politiques de sécurité | RangerAdmin |
| IMPALA | Moteur de requêtes analytiques temps réel | Impalad, Catalogd, Statestored |
