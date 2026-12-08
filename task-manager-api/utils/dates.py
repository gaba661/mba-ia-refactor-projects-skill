"""Datas em UTC "naive", compatíveis com as colunas DateTime existentes."""
from datetime import datetime, timezone

from utils.constants import DATE_FORMAT


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_date(value):
    """Converte 'YYYY-MM-DD' em datetime; devolve None se o formato for inválido."""
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except (TypeError, ValueError):
        return None
