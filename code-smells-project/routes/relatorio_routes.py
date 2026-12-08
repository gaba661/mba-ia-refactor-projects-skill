"""Rotas de relatórios (admin)."""
from flask import Blueprint

from controllers import relatorio_controller as c
from middlewares.auth import require_auth
from utils.constants import TIPO_ADMIN

relatorio_bp = Blueprint("relatorios", __name__)
relatorio_bp.add_url_rule("/relatorios/vendas", "relatorio_vendas",
                          require_auth(TIPO_ADMIN)(c.relatorio_vendas), methods=["GET"])
