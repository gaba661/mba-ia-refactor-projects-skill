from flask import Blueprint

from controllers import admin_controller as c
from middlewares.admin_guard import require_admin_token

admin_bp = Blueprint("admin", __name__)
admin_bp.add_url_rule("/admin/reset-db", "reset_database", require_admin_token(c.reset_database), methods=["POST"])
admin_bp.add_url_rule("/admin/query", "executar_query", require_admin_token(c.executar_query), methods=["POST"])
