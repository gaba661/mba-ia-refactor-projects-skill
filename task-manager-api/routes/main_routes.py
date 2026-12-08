from flask import Blueprint

from controllers import main_controller

main_bp = Blueprint('main', __name__)

# Público
main_bp.add_url_rule('/', view_func=main_controller.index, methods=['GET'])
main_bp.add_url_rule('/health', view_func=main_controller.health, methods=['GET'])
