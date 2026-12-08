"""Rotas de usuários e login."""
from flask import Blueprint

from controllers import usuario_controller as c
from middlewares.auth import require_auth
from utils.constants import TIPO_ADMIN

usuario_bp = Blueprint("usuarios", __name__)
usuario_bp.add_url_rule("/usuarios", "listar_usuarios",
                        require_auth(TIPO_ADMIN)(c.listar_usuarios), methods=["GET"])
usuario_bp.add_url_rule("/usuarios/<int:usuario_id>", "buscar_usuario",
                        require_auth()(c.buscar_usuario), methods=["GET"])  # dono ou admin
usuario_bp.add_url_rule("/usuarios", "criar_usuario", c.criar_usuario, methods=["POST"])
usuario_bp.add_url_rule("/login", "login", c.login, methods=["POST"])
