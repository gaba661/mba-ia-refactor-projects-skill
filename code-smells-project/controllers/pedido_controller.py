"""Fluxo HTTP de pedidos."""
from flask import jsonify, request

from database import get_db
from models import pedido as pedido_model
from services import pedido_service
from utils.validators import validar_pedido, validar_status


def criar_pedido():
    usuario_id, itens = validar_pedido(request.get_json(silent=True))
    resultado = pedido_service.criar_pedido(get_db(), usuario_id, itens)
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201


def listar_pedidos_usuario(usuario_id):
    return jsonify({"dados": pedido_model.listar_por_usuario(get_db(), usuario_id), "sucesso": True}), 200


def listar_todos_pedidos():
    return jsonify({"dados": pedido_model.listar(get_db()), "sucesso": True}), 200


def atualizar_status_pedido(pedido_id):
    novo_status = validar_status(request.get_json(silent=True))
    pedido_service.atualizar_status(get_db(), pedido_id, novo_status)
    return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
