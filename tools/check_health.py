import logging
import os
from datetime import datetime
from tools.database import init_db, get_service, save_health_check, get_uptime

logger = logging.getLogger("tools.check_health")

LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs", "health.log")


def _write_log(records):
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    ko_count = sum(1 for r in records if r["status"] == "KO")
    statut_global = "TOUT OK" if ko_count == 0 else f"{ko_count} INCIDENT(S) DÉTECTÉ(S)"

    lines = [f"=== RAPPORT DE SUPERVISION — {now} ==="]
    for r in records:
        if r["status"] == "OK":
            lines.append(f"  {r['service']:<8}: OK  | uptime: {r.get('uptime', 'N/A')}")
        else:
            lines.append(f"  {r['service']:<8}: KO  | uptime: {r.get('uptime', 'N/A')} | erreur: {r.get('erreur', '')}")
    lines.append(f"STATUT GLOBAL : {statut_global}")
    lines.append("=" * 50)
    lines.append("")

    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    logger.info(f"Log écrit dans {LOG_PATH}")


def check_health(service_name: str = None):
    """
    Vérifie l'état de santé d'un service ou de tous les services supervisés.
    Lit les statuts depuis la base SQLite, enregistre l'historique et écrit un log.
    """
    init_db()
    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    def _build_record(service: dict):
        save_health_check(service["name"], service["status"], service["erreur"], now)
        uptime = get_uptime(service["name"])
        record = {
            "service":   service["name"],
            "status":    service["status"],
            "timestamp": now,
            "uptime":    uptime,
        }
        if service["status"] == "KO":
            record["erreur"] = service["erreur"] or "Erreur inconnue"
            logger.warning(f'{service["name"]} — KO : {record["erreur"]}')
        else:
            logger.info(f'{service["name"]} — OK')
        return record

    if service_name:
        service_name = service_name.upper()
        service = get_service(service_name)
        if not service:
            return {"error": f"Service '{service_name}' introuvable."}
        record = _build_record(service)
        _write_log([record])
        return record

    services = get_service()
    records = [_build_record(s) for s in services]
    _write_log(records)
    return records
