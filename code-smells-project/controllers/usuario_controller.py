"""Fluxo HTTP de usuários e login."""
import logging

from flask import jsonify, request

from database import get_db
from middlewares.auth import ensure_owner_or_role
from models import usuario_model
from services.token_service import emitir_token
from utils.constants import TIPO_ADMIN
from utils.validators import validar_login, validar_usuario

logger = logging.getLogger(__name__)


def listar_usuarios():
    return jsonify({"dados": usuario_model.listar(get_db()), "sucesso": True}), 200


def buscar_usuario(usuario_id):
    ensure_owner_or_role(usuario_id, TIPO_ADMIN)
    usuario = usuario_model.buscar_por_id(get_db(), usuario_id)
    if not usuario:
        return jsonify({"erro": "Usuário não encontrado"}), 404
    return jsonify({"dados": usuario, "sucesso": True}), 200


def criar_usuario():
    dados = validar_usuario(request.get_json(silent=True))
    usuario_id = usuario_model.criar(get_db(), dados["nome"], dados["email"], dados["senha"])
    logger.info("Usuário criado id=%s", usuario_id)
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


def login():
    email, senha = validar_login(request.get_json(silent=True))
    usuario = usuario_model.autenticar(get_db(), email, senha)
    if not usuario:
        logger.info("Falha de login")
        return jsonify({"erro": "Email ou senha inválidos", "sucesso": False}), 401
    logger.info("Login bem-sucedido id=%s", usuario["id"])
    return jsonify({
        "dados": usuario,
        "sucesso": True,
        "mensagem": "Login OK",
        "token": emitir_token(usuario["id"], usuario["tipo"]),
    }), 200
