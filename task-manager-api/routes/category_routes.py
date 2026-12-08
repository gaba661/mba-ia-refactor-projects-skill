from flask import Blueprint

from controllers import category_controller
from middlewares.auth import require_auth
from utils.constants import ROLE_ADMIN

category_bp = Blueprint('categories', __name__)

# Autenticado
category_bp.add_url_rule('/categories', view_func=require_auth()(category_controller.list_categories),
                         methods=['GET'])
# Admin
category_bp.add_url_rule('/categories', view_func=require_auth(ROLE_ADMIN)(category_controller.create_category),
                         methods=['POST'])
category_bp.add_url_rule('/categories/<int:cat_id>',
                         view_func=require_auth(ROLE_ADMIN)(category_controller.update_category), methods=['PUT'])
category_bp.add_url_rule('/categories/<int:cat_id>',
                         view_func=require_auth(ROLE_ADMIN)(category_controller.delete_category), methods=['DELETE'])
