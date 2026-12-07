"""Protege rotas administrativas com o header X-Admin-Token."""
import hmac
from functools import wraps

from flask import current_app, request

from utils.errors import ForbiddenError


def require_admin_token(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        esperado = current_app.config.get("ADMIN_TOKEN")
        recebido = request.headers.get("X-Admin-Token", "")
        if not esperado or not hmac.compare_digest(recebido.encode(), esperado.encode()):
            raise ForbiddenError("Acesso negado")
        return view(*args, **kwargs)

    return wrapper
