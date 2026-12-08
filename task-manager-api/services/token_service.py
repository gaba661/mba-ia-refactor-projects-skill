"""Tokens de acesso assinados e com expiração (itsdangerous, distribuído com o Flask)."""
from flask import current_app
from itsdangerous import BadSignature, URLSafeTimedSerializer

_TOKEN_SALT = 'auth-token'


def _serializer():
    return URLSafeTimedSerializer(current_app.config['SECRET_KEY'], salt=_TOKEN_SALT)


def issue_token(user):
    return _serializer().dumps({'sub': user.id, 'role': user.role})


def verify_token(token):
    """Devolve as claims ou None (assinatura inválida, token expirado ou malformado)."""
    try:
        claims = _serializer().loads(token, max_age=current_app.config['TOKEN_TTL_SECONDS'])
    except BadSignature:  # SignatureExpired é subclasse de BadSignature
        return None
    return claims if isinstance(claims, dict) and isinstance(claims.get('sub'), int) else None
