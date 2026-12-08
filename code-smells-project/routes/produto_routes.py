"""Rotas de produtos: leitura pública, escrita só admin."""
from flask import Blueprint

from controllers import produto_controller as c
from middlewares.auth import require_auth
from utils.constants import TIPO_ADMIN

produto_bp = Blueprint("produtos", __name__)
produto_bp.add_url_rule("/produtos", "listar_produtos", c.listar_produtos, methods=["GET"])
produto_bp.add_url_rule("/produtos/busca", "buscar_produtos", c.buscar_produtos, methods=["GET"])
produto_bp.add_url_rule("/produtos/<int:produto_id>", "buscar_produto", c.buscar_produto, methods=["GET"])
produto_bp.add_url_rule("/produtos", "criar_produto",
                        require_auth(TIPO_ADMIN)(c.criar_produto), methods=["POST"])
produto_bp.add_url_rule("/produtos/<int:produto_id>", "atualizar_produto",
                        require_auth(TIPO_ADMIN)(c.atualizar_produto), methods=["PUT"])
produto_bp.add_url_rule("/produtos/<int:produto_id>", "deletar_produto",
                        require_auth(TIPO_ADMIN)(c.deletar_produto), methods=["DELETE"])
