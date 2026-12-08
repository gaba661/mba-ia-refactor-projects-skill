from flask import jsonify

from controllers.request_utils import read_json_body
from services import category_service
from utils.validators import validate_category_create, validate_category_update


def list_categories():
    result = []
    for category, task_count in category_service.list_categories_with_task_count():
        data = category.to_dict()
        data['task_count'] = task_count
        result.append(data)
    return jsonify(result), 200


def create_category():
    data = validate_category_create(read_json_body())
    return jsonify(category_service.create_category(data).to_dict()), 201


def update_category(cat_id):
    category = category_service.get_category(cat_id)
    changes = validate_category_update(read_json_body(allow_empty=True))
    return jsonify(category_service.update_category(category, changes).to_dict()), 200


def delete_category(cat_id):
    category_service.delete_category(category_service.get_category(cat_id))
    return jsonify({'message': 'Categoria deletada'}), 200
