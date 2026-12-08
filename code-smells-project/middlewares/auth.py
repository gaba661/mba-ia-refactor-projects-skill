"""Autenticação por token Bearer e checagem de papel/propriedade."""
from functools import wraps

from flask import g, request

from database import get_db
from models import usuario_model
from services.token_service import verificar_token
from utils.errors import ForbiddenError, UnauthorizedError


def require_auth(*tipos):
    """Exige token válido; se `tipos` for informado, o usuário precisa ter um deles."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            cabecalho = request.headers.get("Authorization", "")
            claims = verificar_token(cabecalho[7:]) if cabecalho.startswith("Bearer ") else None
            usuario = usuario_model.buscar_por_id(get_db(), claims["sub"]) if claims else None
            if usuario is None:
                raise UnauthorizedError("Autenticação necessária")
            if tipos and usuario["tipo"] not in tipos:
                raise ForbiddenError("Acesso negado")
            g.usuario_atual = usuario
            return view(*args, **kwargs)
        return wrapper
    return decorator


def ensure_owner_or_role(dono_id, *tipos):
    usuario = g.usuario_atual
    if usuario["id"] != dono_id and usuario["tipo"] not in tipos:
        raise ForbiddenError("Acesso negado")
