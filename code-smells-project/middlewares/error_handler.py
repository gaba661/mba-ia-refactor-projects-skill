"""Tratamento central de erros: erros de domínio viram 4xx, o resto vira 500 genérico."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from utils.errors import AppError

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def tratar_erro_de_dominio(erro):
        corpo = {"erro": erro.mensagem}
        corpo.update(erro.extra)
        return jsonify(corpo), erro.status

    @app.errorhandler(Exception)
    def tratar_erro_inesperado(erro):
        if isinstance(erro, HTTPException):
            return erro
        logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
