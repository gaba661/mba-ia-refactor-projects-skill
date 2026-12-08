from flask import Blueprint

from controllers import report_controller
from middlewares.auth import require_auth
from utils.constants import ROLE_ADMIN

report_bp = Blueprint('reports', __name__)

# Admin
report_bp.add_url_rule('/reports/summary', view_func=require_auth(ROLE_ADMIN)(report_controller.summary_report),
                       methods=['GET'])
# Dono ou admin (checado no controller)
report_bp.add_url_rule('/reports/user/<int:user_id>', view_func=require_auth()(report_controller.user_report),
                       methods=['GET'])
