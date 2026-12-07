"""Rotas de sistema: índice da API e health check."""
import logging
import sqlite3

from flask import current_app, jsonify

from database import get_db
from models import pedido as pedido_model
from models import produto as produto_model
from models import usuario as usuario_model
from utils.constants import VERSAO_API

logger = logging.getLogger(__name__)


def index():
    return jsonify({
        "mensagem": "Bem-vindo à API da Loja",
        "versao": VERSAO_API,
        "endpoints": {
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    })


def health_check():
    try:
        conn = get_db()
        counts = {
            "produtos": produto_model.contar(conn),
            "usuarios": usuario_model.contar(conn),
            "pedidos": pedido_model.contar(conn),
        }
    except sqlite3.Error:
        logger.exception("Health check falhou")
        return jsonify({"status": "erro", "detalhes": "Banco de dados indisponível"}), 500
    return jsonify({
        "status": "ok",
        "database": "connected",
        "counts": counts,
        "versao": VERSAO_API,
        "ambiente": current_app.config["AMBIENTE"],
    }), 200
