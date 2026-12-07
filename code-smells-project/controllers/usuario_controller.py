"""Fluxo HTTP de usuários e login."""
import logging

from flask import jsonify, request

from database import get_db
from models import usuario as usuario_model
from utils.errors import NotFoundError, UnauthorizedError
from utils.validators import validar_login, validar_usuario

logger = logging.getLogger(__name__)


def listar_usuarios():
    return jsonify({"dados": usuario_model.listar(get_db()), "sucesso": True}), 200


def buscar_usuario(usuario_id):
    usuario = usuario_model.buscar_por_id(get_db(), usuario_id)
    if not usuario:
        raise NotFoundError("Usuário não encontrado")
    return jsonify({"dados": usuario, "sucesso": True}), 200


def criar_usuario():
    dados = validar_usuario(request.get_json(silent=True))
    usuario_id = usuario_model.criar(get_db(), dados["nome"], dados["email"], dados["senha"])
    logger.info("Usuário criado: id=%s", usuario_id)
    return jsonify({"dados": {"id": usuario_id}, "sucesso": True}), 201


def login():
    email, senha = validar_login(request.get_json(silent=True))
    usuario = usuario_model.autenticar(get_db(), email, senha)
    if not usuario:
        logger.info("Falha de login")
        raise UnauthorizedError("Email ou senha inválidos", com_sucesso=True)
    logger.info("Login bem-sucedido: id=%s", usuario["id"])
    return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200
