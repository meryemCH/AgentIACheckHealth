import pytest
from tools.database import SERVICES
from tools.query_db import query_db


def test_services_not_empty():
    assert len(SERVICES) > 0


def test_services_have_required_fields():
    for service in SERVICES:
        assert "name" in service
        assert "description" in service
        assert "components" in service


def test_query_db_all_services():
    result = query_db()
    assert isinstance(result, list)
    assert len(result) == len(SERVICES)


def test_query_db_known_service():
    result = query_db("HIVE")
    assert result["name"] == "HIVE"
    assert "description" in result
    assert "components" in result


def test_query_db_case_insensitive():
    result = query_db("hbase")
    assert result["name"] == "HBASE"


def test_query_db_all_known_services():
    for service in SERVICES:
        result = query_db(service["name"])
        assert result["name"] == service["name"]
