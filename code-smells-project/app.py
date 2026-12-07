"""Composition root: cria a aplicação, registra rotas e handlers e sobe o servidor."""
import logging

from flask import Flask
from flask_cors import CORS

from config import Config, avisar_config_ausente
from database import close_db, init_db
from middlewares.error_handler import register_error_handlers
from routes import register_routes

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


def create_app(config=Config):
    app = Flask(__name__)
    app.config.from_object(config)
    CORS(app, origins=app.config["CORS_ORIGINS"])

    app.teardown_appcontext(close_db)
    register_routes(app)
    register_error_handlers(app)

    init_db(app.config["DB_PATH"])
    return app


app = create_app()

if __name__ == "__main__":
    avisar_config_ausente()
    logger.info("Servidor iniciado em http://%s:%s", Config.HOST, Config.PORT)
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
