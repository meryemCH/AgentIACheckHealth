"""
Module de monitoring — enregistre chaque requête agent et calcule les agrégats.
"""
import time
from datetime import datetime
from typing import Optional

# Tarifs GPT-4o (USD → EUR, 1 USD ≈ 0.92 EUR)
PRICE_INPUT_PER_TOKEN  = 2.50 / 1_000_000 * 0.92   # €/token input
PRICE_OUTPUT_PER_TOKEN = 10.00 / 1_000_000 * 0.92  # €/token output

# Stockage en mémoire
_records: list[dict] = []


def record_request(
    question: str,
    duration: float,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    error: Optional[str] = None,
) -> dict:
    """Enregistre une requête et retourne l'entrée créée."""
    cost = (prompt_tokens * PRICE_INPUT_PER_TOKEN) + (completion_tokens * PRICE_OUTPUT_PER_TOKEN)
    entry = {
        "timestamp":         datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "question":          question[:200],  # tronquer les questions très longues
        "duration_s":        round(duration, 3),
        "prompt_tokens":     prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens":      prompt_tokens + completion_tokens,
        "cost_eur":          round(cost, 6),
        "error":             error,
    }
    _records.append(entry)
    return entry


def get_records() -> list[dict]:
    """Retourne toutes les entrées enregistrées."""
    return list(_records)


def get_aggregates() -> dict:
    """Calcule les agrégats sur l'ensemble des requêtes."""
    total = len(_records)
    if total == 0:
        return {
            "total_requests":      0,
            "resolved":            0,
            "errors":              0,
            "auto_resolution_rate": 0.0,
            "avg_duration_s":      0.0,
            "avg_cost_eur":        0.0,
            "total_cost_eur":      0.0,
            "total_tokens":        0,
            "error_rate":          0.0,
        }

    errors    = sum(1 for r in _records if r["error"] is not None)
    resolved  = total - errors
    durations = [r["duration_s"] for r in _records]
    costs     = [r["cost_eur"]   for r in _records]
    tokens    = [r["total_tokens"] for r in _records]

    return {
        "total_requests":       total,
        "resolved":             resolved,
        "errors":               errors,
        "auto_resolution_rate": round(resolved / total * 100, 1),
        "avg_duration_s":       round(sum(durations) / total, 2),
        "avg_cost_eur":         round(sum(costs) / total, 6),
        "total_cost_eur":       round(sum(costs), 6),
        "total_tokens":         sum(tokens),
        "error_rate":           round(errors / total * 100, 1),
    }
