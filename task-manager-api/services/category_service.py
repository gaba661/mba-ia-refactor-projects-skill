from database import db
from models.category import Category
from models.task import Task
from utils.errors import NotFoundError

CATEGORY_NOT_FOUND = 'Categoria não encontrada'


def get_category_or_404(category_id):
    category = Category.get(category_id)
    if category is None:
        raise NotFoundError(CATEGORY_NOT_FOUND)
    return category


def list_categories():
    task_counts = Task.count_by_category()
    result = []
    for category in Category.list_all():
        data = category.to_dict()
        data['task_count'] = task_counts.get(category.id, 0)
        result.append(data)
    return result


def create_category(fields):
    category = Category(**fields)
    db.session.add(category)
    db.session.commit()
    return category


def update_category(category, fields):
    for name, value in fields.items():
        setattr(category, name, value)
    db.session.commit()
    return category


def delete_category(category_id):
    category = get_category_or_404(category_id)
    db.session.delete(category)
    db.session.commit()
