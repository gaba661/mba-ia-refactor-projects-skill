"""Rotas administrativas (exigem papel admin)."""
import logging
import sqlite3

from flask import jsonify, request

from database import get_db, get_readonly_db, limpar_dados
from utils.errors import ValidationError
from utils.validators import validar_query_admin

logger = logging.getLogger(__name__)


def reset_database():
    limpar_dados(get_db())
    logger.warning("Banco de dados resetado")
    return jsonify({"mensagem": "Banco de dados resetado", "sucesso": True}), 200


def executar_query():
    query = validar_query_admin(request.get_json(silent=True))
    conn = get_readonly_db()
    try:
        linhas = conn.execute(query).fetchall()
    except sqlite3.Error:
        raise ValidationError("Query inválida (apenas uma consulta SELECT, somente leitura)")
    finally:
        conn.close()
    return jsonify({"dados": [dict(linha) for linha in linhas], "sucesso": True}), 200
