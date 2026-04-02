import logging
from tools.database import init_db, get_service

logger = logging.getLogger("tools.query_db")


def query_db(service_name: str = None):
    """
    Interroge la base de données SQLite des services supervisés.
    Retourne les informations d'un service spécifique ou de tous les services.
    Paramètre optionnel : service_name (HIVE, HBASE, YARN, RANGER, IMPALA).
    """
    init_db()
    logger.info(f"Appel query_db : service_name={service_name}")

    if service_name:
        service_name = service_name.upper()
        service = get_service(service_name)
        if not service:
            logger.warning(f"Service inconnu : {service_name}")
            return {"error": f"Service '{service_name}' introuvable. Services disponibles : HIVE, HBASE, YARN, RANGER, IMPALA"}
        logger.info(f"Service trouvé : {service}")
        return service

    services = get_service()
    logger.info(f"Retour de tous les services ({len(services)})")
    return services
