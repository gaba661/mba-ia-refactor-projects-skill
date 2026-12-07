from flask import jsonify, request

from services import task_service
from utils.validators import validate_task_create, validate_task_search, validate_task_update


def list_tasks():
    return jsonify(task_service.list_tasks()), 200


def get_task(task_id):
    return jsonify(task_service.get_task_or_404(task_id).to_dict_with_overdue()), 200


def create_task():
    fields = validate_task_create(request.get_json())
    return jsonify(task_service.create_task(fields).to_dict()), 201


def update_task(task_id):
    task_service.get_task_or_404(task_id)
    fields = validate_task_update(request.get_json())
    return jsonify(task_service.update_task(task_id, fields).to_dict()), 200


def delete_task(task_id):
    task_service.delete_task(task_id)
    return jsonify({'message': 'Task deletada com sucesso'}), 200


def search_tasks():
    filters = validate_task_search(request.args)
    return jsonify([task.to_dict() for task in task_service.search_tasks(filters)]), 200


def task_stats():
    return jsonify(task_service.task_stats()), 200
