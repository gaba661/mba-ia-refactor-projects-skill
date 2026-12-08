"""Leitura do corpo JSON da requisição."""
from flask import request

from utils.errors import ValidationError


def read_json_body(allow_empty=False):
    """Corpo JSON como dict. Content-Type errado ou JSON malformado mantêm os status do Flask (415/400)."""
    data = request.get_json()
    if data is None or (not data and not allow_empty) or not isinstance(data, dict):
        raise ValidationError('Dados inválidos')
    return data
