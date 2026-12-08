from flask import jsonify

from controllers.request_utils import read_json_body
from middlewares.auth import current_user, ensure_owner_or_elevated, is_elevated
from services import user_service
from utils.dates import utc_now
from utils.validators import validate_user_create, validate_user_update


def list_users():
    result = []
    for user, task_count in user_service.list_users_with_task_count():
        data = user.to_dict()
        data['task_count'] = task_count
        result.append(data)
    return jsonify(result), 200


def get_user(user_id):
    ensure_owner_or_elevated(user_id)
    data = user_service.get_user(user_id).to_dict()
    data['tasks'] = [task.to_dict() for task in user_service.list_user_tasks(user_id)]
    return jsonify(data), 200


def create_user():
    data = validate_user_create(read_json_body())
    user = user_service.create_user(data, caller_is_admin=is_elevated(current_user()))
    return jsonify(user.to_dict()), 201


def update_user(user_id):
    ensure_owner_or_elevated(user_id)
    user = user_service.get_user(user_id)
    changes = validate_user_update(read_json_body(), allow_privileged_fields=is_elevated(current_user()))
    return jsonify(user_service.update_user(user, changes).to_dict()), 200


def delete_user(user_id):
    user_service.delete_user(user_service.get_user(user_id))
    return jsonify({'message': 'Usuário deletado com sucesso'}), 200


def get_user_tasks(user_id):
    ensure_owner_or_elevated(user_id)
    user_service.get_user(user_id)
    now = utc_now()
    return jsonify([task.to_user_task_dict(now) for task in user_service.list_user_tasks(user_id)]), 200
