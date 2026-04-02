import os
import pytest
from tools.check_health import check_health, LOG_PATH


def test_check_health_tous_les_services_retourne_liste():
    result = check_health()
    assert isinstance(result, list)
    assert len(result) > 0


def test_check_health_tous_les_services_champs_requis():
    result = check_health()
    for record in result:
        assert "service" in record
        assert "status" in record
        assert "timestamp" in record
        assert "uptime" in record


def test_check_health_service_connu():
    result = check_health("HIVE")
    assert isinstance(result, dict)
    assert result["service"] == "HIVE"
    assert result["status"] in ("OK", "KO")


def test_check_health_case_insensitive():
    result = check_health("hbase")
    assert result["service"] == "HBASE"


def test_check_health_service_ko_a_champ_erreur():
    result = check_health("HBASE")
    if result["status"] == "KO":
        assert "erreur" in result
        assert result["erreur"] is not None


def test_check_health_service_ok_sans_champ_erreur():
    result = check_health("HIVE")
    if result["status"] == "OK":
        assert "erreur" not in result


def test_check_health_service_inconnu_retourne_erreur():
    result = check_health("INCONNU")
    assert "error" in result


def test_check_health_cree_fichier_log():
    if os.path.exists(LOG_PATH):
        os.remove(LOG_PATH)
    check_health()
    assert os.path.exists(LOG_PATH)


def test_check_health_log_contient_rapport():
    check_health()
    with open(LOG_PATH, encoding="utf-8") as f:
        content = f.read()
    assert "RAPPORT DE SUPERVISION" in content
    assert "STATUT GLOBAL" in content
