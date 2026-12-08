from flask import jsonify

from controllers.request_utils import read_json_body
from services import user_service
from services.token_service import issue_token
from utils.validators import validate_login


def login():
    email, password = validate_login(read_json_body())
    user = user_service.authenticate(email, password)
    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        'token': issue_token(user),
    }), 200
