"""Autenticação por token Bearer e checagem de papel/ownership (T-13)."""
from functools import wraps

from flask import g, request

from models.user import User
from services.token_service import verify_token
from utils.constants import ELEVATED_ROLES
from utils.errors import ForbiddenError, UnauthorizedError

_BEARER_PREFIX = 'Bearer '


def _user_from_request():
    header = request.headers.get('Authorization', '')
    if not header.startswith(_BEARER_PREFIX):
        return None
    claims = verify_token(header[len(_BEARER_PREFIX):].strip())
    if claims is None:
        return None
    user = User.find_by_id(claims['sub'])  # recarrega: conta removida/inativa invalida o token
    if user is None or not user.active:
        return None
    return user


def require_auth(*roles):
    """Exige token válido; com `roles`, exige também um desses papéis."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = _user_from_request()
            if user is None:
                raise UnauthorizedError('Autenticação necessária')
            if roles and user.role not in roles:
                raise ForbiddenError('Acesso negado')
            g.current_user = user
            return view(*args, **kwargs)
        return wrapper
    return decorator


def optional_auth(view):
    """Rotas públicas que se comportam diferente para um admin autenticado."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        g.current_user = _user_from_request()
        return view(*args, **kwargs)
    return wrapper


def current_user():
    return g.get('current_user')


def is_elevated(user):
    return user is not None and user.role in ELEVATED_ROLES


def ensure_owner_or_elevated(owner_id):
    user = current_user()
    if user is None or (user.id != owner_id and not is_elevated(user)):
        raise ForbiddenError('Acesso negado')
