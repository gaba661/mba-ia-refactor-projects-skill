"""Emissão e verificação de tokens assinados e com expiração."""
from flask import current_app
from itsdangerous import BadSignature, URLSafeTimedSerializer


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="auth-token")


def emitir_token(usuario_id, tipo):
    return _serializer().dumps({"sub": usuario_id, "tipo": tipo})


def verificar_token(token):
    """Devolve as claims ou None (assinatura inválida, expirado ou malformado)."""
    try:
        claims = _serializer().loads(token, max_age=current_app.config["TOKEN_TTL_SECONDS"])
    except BadSignature:
        return None
    return claims if isinstance(claims, dict) and "sub" in claims else None
