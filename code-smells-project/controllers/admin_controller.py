"""Rotas administrativas (protegidas por ADMIN_TOKEN em routes/admin_routes.py)."""
import logging
import sqlite3

from flask import current_app, jsonify, request

from database import get_db
from models import admin as admin_model
from utils.errors import ValidationError

logger = logging.getLogger(__name__)


def reset_database():
    admin_model.resetar(get_db())
    logger.warning("BANCO DE DADOS RESETADO via /admin/reset-db")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


def executar_query():
    dados = request.get_json(silent=True)
    query = dados.get("sql", "") if isinstance(dados, dict) else ""
    if not query or not isinstance(query, str):
        raise ValidationError("Query não informada")
    if not query.strip().upper().startswith("SELECT"):
        raise ValidationError("Apenas consultas SELECT são permitidas")
    try:
        resultado = admin_model.consultar_somente_leitura(current_app.config["DB_PATH"], query)
    except sqlite3.Error:
        raise ValidationError("Query inválida")
    return jsonify({"dados": resultado, "sucesso": True}), 200
