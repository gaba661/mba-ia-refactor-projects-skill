"""Fluxos de tasks: validação de referências, gravação e estatísticas."""
import logging

from database import db
from models.category import Category
from models.task import Task
from models.user import User
from utils.constants import STATUS_CANCELLED, STATUS_DONE, STATUS_IN_PROGRESS, STATUS_PENDING
from utils.dates import utc_now
from utils.errors import NotFoundError
from utils.helpers import calculate_percentage

logger = logging.getLogger(__name__)

TASK_NOT_FOUND = 'Task não encontrada'


def get_task_or_404(task_id):
    task = Task.get(task_id)
    if task is None:
        raise NotFoundError(TASK_NOT_FOUND)
    return task


def _ensure_references(fields):
    if fields.get('user_id') and User.get(fields['user_id']) is None:
        raise NotFoundError('Usuário não encontrado')
    if fields.get('category_id') and Category.get(fields['category_id']) is None:
        raise NotFoundError('Categoria não encontrada')


def list_tasks():
    result = []
    for task in Task.list_with_relations():
        data = task.to_dict_with_overdue()
        data['user_name'] = task.user.name if task.user else None
        data['category_name'] = task.category.name if task.category else None
        result.append(data)
    return result


def create_task(fields):
    _ensure_references(fields)
    task = Task(**fields)
    db.session.add(task)
    db.session.commit()
    logger.info('Task criada: id=%s', task.id)
    return task


def update_task(task_id, fields):
    task = get_task_or_404(task_id)
    _ensure_references(fields)
    for name, value in fields.items():
        setattr(task, name, value)
    task.updated_at = utc_now()
    db.session.commit()
    logger.info('Task atualizada: id=%s', task.id)
    return task


def delete_task(task_id):
    task = get_task_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    logger.info('Task deletada: id=%s', task_id)


def search_tasks(filters):
    return Task.search(**filters)


def task_stats():
    total = Task.count()
    by_status = Task.count_by_status()
    done = by_status.get(STATUS_DONE, 0)
    return {
        'total': total,
        'pending': by_status.get(STATUS_PENDING, 0),
        'in_progress': by_status.get(STATUS_IN_PROGRESS, 0),
        'done': done,
        'cancelled': by_status.get(STATUS_CANCELLED, 0),
        'overdue': Task.count_overdue(utc_now()),
        'completion_rate': calculate_percentage(done, total),
    }
