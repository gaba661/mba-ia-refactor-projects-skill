from flask import jsonify, request

from services import user_service
from utils.validators import validate_login, validate_user_create, validate_user_update


def list_users():
    return jsonify(user_service.list_users()), 200


def get_user(user_id):
    return jsonify(user_service.get_user_with_tasks(user_id)), 200


def create_user():
    fields = validate_user_create(request.get_json())
    return jsonify(user_service.create_user(fields).to_dict()), 201


def update_user(user_id):
    user_service.get_user_or_404(user_id)
    fields = validate_user_update(request.get_json())
    return jsonify(user_service.update_user(user_id, fields).to_dict()), 200


def delete_user(user_id):
    user_service.delete_user(user_id)
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


def get_user_tasks(user_id):
    return jsonify(user_service.list_user_tasks(user_id)), 200


def login():
    email, password = validate_login(request.get_json())
    user = user_service.authenticate(email, password)
    return jsonify({
        'message': 'Login realizado com sucesso',
        'user': user.to_dict(),
        # token não verificável mantido por contrato (autenticação real está pendente)
        'token': 'fake-jwt-token-' + str(user.id),
    }), 200
