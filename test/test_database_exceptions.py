import pytest
from tools.query_db import query_db


def test_query_db_unknown_service_returns_error():
    result = query_db("UNKNOWN_SERVICE")
    assert "error" in result


def test_query_db_unknown_service_error_message():
    result = query_db("FAKE")
    assert "FAKE" in result["error"]


def test_query_db_empty_string():
    result = query_db("")
    assert isinstance(result, list)


def test_query_db_none():
    result = query_db(None)
    assert isinstance(result, list)


def test_query_db_numeric_string():
    result = query_db("12345")
    assert "error" in result


def test_query_db_special_characters():
    result = query_db("@#$%")
    assert "error" in result


def test_query_db_partial_name():
    result = query_db("HIV")
    assert "error" in result
