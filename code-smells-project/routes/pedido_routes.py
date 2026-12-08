"""Rotas de pedidos."""
from flask import Blueprint

from controllers import pedido_controller as c
from middlewares.auth import require_auth
from utils.constants import TIPO_ADMIN

pedido_bp = Blueprint("pedidos", __name__)
pedido_bp.add_url_rule("/pedidos", "criar_pedido",
                       require_auth()(c.criar_pedido), methods=["POST"])  # usuario_id = próprio ou admin
pedido_bp.add_url_rule("/pedidos", "listar_todos_pedidos",
                       require_auth(TIPO_ADMIN)(c.listar_todos_pedidos), methods=["GET"])
pedido_bp.add_url_rule("/pedidos/usuario/<int:usuario_id>", "listar_pedidos_usuario",
                       require_auth()(c.listar_pedidos_usuario), methods=["GET"])  # dono ou admin
pedido_bp.add_url_rule("/pedidos/<int:pedido_id>/status", "atualizar_status_pedido",
                       require_auth(TIPO_ADMIN)(c.atualizar_status_pedido), methods=["PUT"])
