import sqlite3
import json
import os
import logging

logger = logging.getLogger("tools.database")

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "services.db")

SEED_SERVICES = [
    {
        "name": "HIVE",
        "description": "Moteur de requêtes SQL sur Hadoop",
        "components": ["HiveServer2", "Metastore"],
        "status": "OK",
        "erreur": None,
    },
    {
        "name": "HBASE",
        "description": "Base de données NoSQL distribuée",
        "components": ["HMaster", "RegionServers"],
        "status": "KO",
        "erreur": "HMaster unreachable — ZooKeeper session expirée",
    },
    {
        "name": "YARN",
        "description": "Gestionnaire de ressources du cluster",
        "components": ["ResourceManager", "NodeManagers"],
        "status": "OK",
        "erreur": None,
    },
    {
        "name": "RANGER",
        "description": "Gestion des politiques de sécurité et des accès",
        "components": ["RangerAdmin"],
        "status": "KO",
        "erreur": "RangerAdmin HTTP 503 — service indisponible",
    },
    {
        "name": "IMPALA",
        "description": "Moteur de requêtes analytiques temps réel",
        "components": ["Impalad", "Catalogd", "Statestored"],
        "status": "OK",
        "erreur": None,
    },
]


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS services (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT UNIQUE NOT NULL,
            description TEXT,
            components  TEXT,
            status      TEXT NOT NULL DEFAULT 'OK',
            erreur      TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS health_checks (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            service_name TEXT NOT NULL,
            status       TEXT NOT NULL,
            erreur       TEXT,
            timestamp    TEXT NOT NULL,
            FOREIGN KEY (service_name) REFERENCES services(name)
        )
    """)

    for svc in SEED_SERVICES:
        cur.execute(
            """INSERT OR IGNORE INTO services (name, description, components, status, erreur)
               VALUES (?, ?, ?, ?, ?)""",
            (
                svc["name"],
                svc["description"],
                json.dumps(svc["components"]),
                svc["status"],
                svc["erreur"],
            )
        )

    conn.commit()
    conn.close()
    logger.info(f"Base de données initialisée : {DB_PATH}")


def get_service(service_name: str = None):
    conn = get_connection()
    cur = conn.cursor()
    if service_name:
        cur.execute("SELECT * FROM services WHERE name = ?", (service_name.upper(),))
        row = cur.fetchone()
        conn.close()
        if not row:
            return None
        return {
            "name":        row["name"],
            "description": row["description"],
            "components":  json.loads(row["components"]),
            "status":      row["status"],
            "erreur":      row["erreur"],
        }
    else:
        cur.execute("SELECT * FROM services ORDER BY name")
        rows = cur.fetchall()
        conn.close()
        return [
            {
                "name":        r["name"],
                "description": r["description"],
                "components":  json.loads(r["components"]),
                "status":      r["status"],
                "erreur":      r["erreur"],
            }
            for r in rows
        ]


def save_health_check(service_name: str, status: str, erreur: str = None, timestamp: str = None):
    from datetime import datetime
    if not timestamp:
        timestamp = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO health_checks (service_name, status, erreur, timestamp) VALUES (?, ?, ?, ?)",
        (service_name, status, erreur, timestamp)
    )
    conn.commit()
    conn.close()


def get_uptime(service_name: str, last_n: int = 100) -> str:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT status FROM health_checks WHERE service_name = ? ORDER BY id DESC LIMIT ?",
        (service_name, last_n)
    )
    rows = cur.fetchall()
    conn.close()
    if not rows:
        return "N/A"
    ok_count = sum(1 for r in rows if r["status"] == "OK")
    return f"{(ok_count / len(rows) * 100):.1f}%"
