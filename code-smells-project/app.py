"""Raiz de composição: cria a aplicação e sobe o servidor (python app.py)."""
import logging

from flask import Flask
from flask_cors import CORS

from config import Config
from database import close_db, init_db
from middlewares.error_handler import register_error_handlers
from routes import register_routes

logger = logging.getLogger(__name__)


def create_app(config_class=Config):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = Flask(__name__)
    app.config.from_object(config_class)
    if app.config["SECRET_KEY_GERADA"]:
        logger.warning("SECRET_KEY não definida; usando chave aleatória (tokens expiram ao reiniciar)")

    CORS(app, origins=[o.strip() for o in app.config["CORS_ORIGINS"].split(",")])
    app.teardown_appcontext(close_db)
    register_routes(app)
    register_error_handlers(app)
    init_db(app)
    return app


app = create_app()


if __name__ == "__main__":
    logger.info("Servidor iniciado em http://localhost:%s", app.config["PORT"])
    app.run(host=app.config["HOST"], port=app.config["PORT"], debug=app.config["DEBUG"])
