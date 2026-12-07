from datetime import datetime, timezone

DATE_FORMAT = '%Y-%m-%d'


def utc_now():
    """UTC atual sem tzinfo (mesmo formato das colunas DateTime existentes)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_date(value):
    """Converte 'YYYY-MM-DD' em datetime; devolve None se inválido."""
    if not isinstance(value, str):
        return None
    try:
        return datetime.strptime(value, DATE_FORMAT)
    except ValueError:
        return None
