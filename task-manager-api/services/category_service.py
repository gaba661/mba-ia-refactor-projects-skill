"""CRUD de categorias."""
from database import db
from models.category import Category
from models.task import Task
from utils.errors import NotFoundError


def get_category(category_id):
    category = Category.find_by_id(category_id)
    if category is None:
        raise NotFoundError('Categoria não encontrada')
    return category


def list_categories_with_task_count():
    counts = Task.count_by_category()
    return [(category, counts.get(category.id, 0)) for category in Category.list_all()]


def create_category(data):
    category = Category(name=data['name'], description=data['description'], color=data['color'])
    db.session.add(category)
    db.session.commit()
    return category


def update_category(category, changes):
    for field, value in changes.items():
        setattr(category, field, value)
    db.session.commit()
    return category


def delete_category(category):
    db.session.delete(category)
    db.session.commit()
