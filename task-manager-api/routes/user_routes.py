from flask import Blueprint

from controllers import user_controller
from middlewares.auth import optional_auth, require_auth
from utils.constants import ROLE_ADMIN

user_bp = Blueprint('users', __name__)

# Público (auto-cadastro com papel padrão; só um admin autenticado escolhe o papel)
user_bp.add_url_rule('/users', view_func=optional_auth(user_controller.create_user), methods=['POST'])
# Admin
user_bp.add_url_rule('/users', view_func=require_auth(ROLE_ADMIN)(user_controller.list_users), methods=['GET'])
user_bp.add_url_rule('/users/<int:user_id>', view_func=require_auth(ROLE_ADMIN)(user_controller.delete_user),
                     methods=['DELETE'])
# Dono ou admin (checado no controller)
user_bp.add_url_rule('/users/<int:user_id>', view_func=require_auth()(user_controller.get_user), methods=['GET'])
user_bp.add_url_rule('/users/<int:user_id>', view_func=require_auth()(user_controller.update_user), methods=['PUT'])
user_bp.add_url_rule('/users/<int:user_id>/tasks', view_func=require_auth()(user_controller.get_user_tasks),
                     methods=['GET'])
