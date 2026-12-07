"""Tratamento central de erros: erros de domínio e falhas inesperadas viram JSON."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from database import db
from utils.errors import AppError

logger = logging.getLogger(__name__)

INTERNAL_ERROR = 'Erro interno'


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        db.session.rollback()
        return jsonify({'error': error.message}), error.status

    @app.errorhandler(Exception)
    def handle_unexpected(error):
        if isinstance(error, HTTPException):
            return error  # 404/405/415 do Flask mantêm o comportamento original
        db.session.rollback()
        logger.exception('Erro não tratado')
        return jsonify({'error': INTERNAL_ERROR}), 500
