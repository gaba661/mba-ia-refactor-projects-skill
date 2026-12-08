"""Rotas administrativas perigosas: somente admin."""
from flask import Blueprint

from controllers import admin_controller as c
from middlewares.auth import require_auth
from utils.constants import TIPO_ADMIN

admin_bp = Blueprint("admin", __name__)
admin_bp.add_url_rule("/admin/reset-db", "reset_database",
                      require_auth(TIPO_ADMIN)(c.reset_database), methods=["POST"])
admin_bp.add_url_rule("/admin/query", "executar_query",
                      require_auth(TIPO_ADMIN)(c.executar_query), methods=["POST"])
