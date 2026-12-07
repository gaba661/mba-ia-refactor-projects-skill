import logging
import secrets

from flask import Flask
from flask_cors import CORS

from config import Config
from database import db
from middlewares.error_handler import register_error_handlers
from routes import register_routes

logger = logging.getLogger(__name__)


def create_app(config=Config):
    """Composition root: configura, conecta e registra rotas e handlers."""
    if not logging.getLogger().handlers:
        logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s: %(message)s')

    app = Flask(__name__)
    app.config.from_object(config)
    if not app.config.get('SECRET_KEY'):
        app.config['SECRET_KEY'] = secrets.token_hex(32)
        logger.warning('SECRET_KEY não definida; usando chave aleatória nesta execução')

    CORS(app, origins=app.config['CORS_ORIGINS'])
    db.init_app(app)
    register_routes(app)
    register_error_handlers(app)

    import models  # noqa: F401  (registra as tabelas antes do create_all)
    with app.app_context():
        db.create_all()
    return app


app = create_app()

if __name__ == '__main__':
    app.run(host=app.config['HOST'], port=app.config['PORT'], debug=app.config['DEBUG'])
