"""Tratamento central de erros: erros de domínio viram JSON; o resto vira 500 genérico."""
import logging

from flask import jsonify
from werkzeug.exceptions import HTTPException

from utils.errors import AppError

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def erro_de_dominio(erro):
        corpo = {"erro": erro.mensagem}
        if erro.com_sucesso:
            corpo["sucesso"] = False
        return jsonify(corpo), erro.status

    @app.errorhandler(Exception)
    def erro_inesperado(erro):
        if isinstance(erro, HTTPException):
            return erro
        logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
