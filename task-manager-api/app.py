"""Composition root: cria o app, carrega a config, registra rotas e handlers de erro."""
import logging
import secrets

from flask import Flask
from flask_cors import CORS

from config import Config
from database import db
from middlewares.error_handler import register_error_handlers
from routes import register_routes

logger = logging.getLogger(__name__)


def _ensure_secret_key(app):
    if not app.config.get('SECRET_KEY'):
        app.config['SECRET_KEY'] = secrets.token_hex(32)
        logger.warning('SECRET_KEY não definida; usando chave aleatória (tokens expiram ao reiniciar)')


def _cors_origins(value):
    origins = [origin.strip() for origin in value.split(',') if origin.strip()]
    return '*' if origins in ([], ['*']) else origins


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    logging.basicConfig(level=app.config['LOG_LEVEL'], format='%(asctime)s %(levelname)s %(name)s: %(message)s')
    _ensure_secret_key(app)

    CORS(app, origins=_cors_origins(app.config['CORS_ORIGINS']))
    db.init_app(app)
    register_routes(app)
    register_error_handlers(app)

    with app.app_context():
        import models  # noqa: F401 — registra as tabelas antes do create_all
        db.create_all()
    return app


app = create_app()

if __name__ == '__main__':
    app.run(host=app.config['HOST'], port=app.config['PORT'], debug=app.config['DEBUG'])
