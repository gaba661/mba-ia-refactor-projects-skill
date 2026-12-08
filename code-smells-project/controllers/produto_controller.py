"""Fluxo HTTP de produtos."""
import logging

from flask import jsonify, request

from database import get_db
from models import produto_model
from utils.validators import validar_busca, validar_produto

logger = logging.getLogger(__name__)


def _nao_encontrado():
    return jsonify({"erro": "Produto não encontrado", "sucesso": False}), 404


def listar_produtos():
    produtos = produto_model.listar(get_db())
    logger.info("Listando %d produtos", len(produtos))
    return jsonify({"dados": produtos, "sucesso": True}), 200


def buscar_produto(produto_id):
    produto = produto_model.buscar_por_id(get_db(), produto_id)
    if not produto:
        return _nao_encontrado()
    return jsonify({"dados": produto, "sucesso": True}), 200


def buscar_produtos():
    filtros = validar_busca(request.args)
    resultados = produto_model.buscar(get_db(), **filtros)
    return jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}), 200


def criar_produto():
    dados = validar_produto(request.get_json(silent=True))
    produto_id = produto_model.criar(get_db(), dados)
    logger.info("Produto criado com ID %s", produto_id)
    return jsonify({"dados": {"id": produto_id}, "sucesso": True, "mensagem": "Produto criado"}), 201


def atualizar_produto(produto_id):
    conn = get_db()
    if not produto_model.buscar_por_id(conn, produto_id):
        return jsonify({"erro": "Produto não encontrado"}), 404
    dados = validar_produto(request.get_json(silent=True), completo=False)
    produto_model.atualizar(conn, produto_id, dados)
    return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200


def deletar_produto(produto_id):
    conn = get_db()
    if not produto_model.buscar_por_id(conn, produto_id):
        return jsonify({"erro": "Produto não encontrado"}), 404
    produto_model.deletar(conn, produto_id)
    logger.info("Produto %s deletado", produto_id)
    return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200
