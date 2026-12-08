"""Fluxos de tasks: criação/atualização com checagem de referências e transação."""
import logging

from database import db
from models.category import Category
from models.task import Task
from models.user import User
from utils.dates import utc_now
from utils.errors import NotFoundError

logger = logging.getLogger(__name__)


def _to_id(value):
    if isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _resolve_reference(model, value, not_found_message):
    if not value:
        return None
    entity_id = _to_id(value)
    if entity_id is None or model.find_by_id(entity_id) is None:
        raise NotFoundError(not_found_message)
    return entity_id


def get_task(task_id):
    task = Task.find_by_id(task_id)
    if task is None:
        raise NotFoundError('Task não encontrada')
    return task


def list_tasks():
    return Task.list_with_relations()


def search_tasks(text, status, priority, user_id):
    return Task.search(text=text, status=status, priority=priority, user_id=user_id)


def create_task(data):
    user_id = _resolve_reference(User, data['user_id'], 'Usuário não encontrado')
    category_id = _resolve_reference(Category, data['category_id'], 'Categoria não encontrada')
    task = Task(
        title=data['title'],
        description=data['description'],
        status=data['status'],
        priority=data['priority'],
        user_id=user_id,
        category_id=category_id,
        due_date=data['due_date'],
        tags=data['tags'],
    )
    db.session.add(task)
    db.session.commit()
    logger.info('Task criada: id=%s', task.id)
    return task


def update_task(task, changes):
    if 'user_id' in changes:
        changes['user_id'] = _resolve_reference(User, changes['user_id'], 'Usuário não encontrado')
    if 'category_id' in changes:
        changes['category_id'] = _resolve_reference(Category, changes['category_id'], 'Categoria não encontrada')
    for field, value in changes.items():
        setattr(task, field, value)
    task.updated_at = utc_now()
    db.session.commit()
    logger.info('Task atualizada: id=%s', task.id)
    return task


def delete_task(task):
    task_id = task.id
    db.session.delete(task)
    db.session.commit()
    logger.info('Task deletada: id=%s', task_id)
