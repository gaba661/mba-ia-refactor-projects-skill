"""Configuração da aplicação lida de variáveis de ambiente."""
import logging
import os
import secrets

logger = logging.getLogger(__name__)


def _env_bool(nome, padrao="0"):
    return os.environ.get(nome, padrao).strip().lower() in ("1", "true", "yes", "on")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = _env_bool("FLASK_DEBUG")
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", "5000"))
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    # Sem ADMIN_TOKEN as rotas /admin/* ficam desabilitadas (403).
    ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN") or None
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")
    AMBIENTE = os.environ.get("APP_ENV", "producao")


def avisar_config_ausente():
    if "SECRET_KEY" not in os.environ:
        logger.warning("SECRET_KEY não definida; usando chave aleatória nesta execução")
    if not Config.ADMIN_TOKEN:
        logger.info("ADMIN_TOKEN não definido; rotas /admin/* desabilitadas")
