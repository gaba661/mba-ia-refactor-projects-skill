"""Configuração da aplicação, lida de variáveis de ambiente."""
import os
import secrets


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    SECRET_KEY_GERADA = not os.environ.get("SECRET_KEY")
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", "5000"))
    DB_PATH = os.environ.get("DB_PATH", "loja.db")
    TOKEN_TTL_SECONDS = int(os.environ.get("TOKEN_TTL_SECONDS", "3600"))
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")
    AMBIENTE = os.environ.get("AMBIENTE", "producao")
    # Senhas dos usuários de exemplo criados no primeiro boot (sem valor fixo no código).
    SEED_ADMIN_PASSWORD = os.environ.get("SEED_ADMIN_PASSWORD")
    SEED_CLIENT_PASSWORD = os.environ.get("SEED_CLIENT_PASSWORD")
