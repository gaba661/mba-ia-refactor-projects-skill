from flask import jsonify, request

from controllers.request_utils import read_json_body
from middlewares.auth import ensure_owner_or_elevated
from services import report_service, task_service
from utils.dates import utc_now
from utils.validators import parse_optional_int, validate_task_create, validate_task_update


def _ensure_can_modify(task):
    # Task atribuída: só o responsável ou um admin altera. Sem responsável: qualquer usuário autenticado.
    if task.user_id is not None:
        ensure_owner_or_elevated(task.user_id)


def list_tasks():
    now = utc_now()
    return jsonify([task.to_list_dict(now) for task in task_service.list_tasks()]), 200


def get_task(task_id):
    return jsonify(task_service.get_task(task_id).to_detail_dict()), 200


def create_task():
    data = validate_task_create(read_json_body())
    return jsonify(task_service.create_task(data).to_dict()), 201


def update_task(task_id):
    task = task_service.get_task(task_id)
    _ensure_can_modify(task)
    changes = validate_task_update(read_json_body())
    return jsonify(task_service.update_task(task, changes).to_dict()), 200


def delete_task(task_id):
    task = task_service.get_task(task_id)
    _ensure_can_modify(task)
    task_service.delete_task(task)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


def search_tasks():
    tasks = task_service.search_tasks(
        text=request.args.get('q', ''),
        status=request.args.get('status', ''),
        priority=parse_optional_int(request.args.get('priority'), 'Prioridade inválida'),
        user_id=parse_optional_int(request.args.get('user_id'), 'Usuário inválido'),
    )
    return jsonify([task.to_dict() for task in tasks]), 200


def task_stats():
    return jsonify(report_service.task_stats()), 200
