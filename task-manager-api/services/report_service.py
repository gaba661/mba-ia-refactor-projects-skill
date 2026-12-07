"""Relatórios agregados (cruza tasks, usuários e categorias)."""
from datetime import timedelta

from models.category import Category
from models.task import Task
from models.user import User
from utils.constants import (
    HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS, STATUS_CANCELLED, STATUS_DONE,
    STATUS_IN_PROGRESS, STATUS_PENDING, VALID_STATUSES,
)
from utils.dates import utc_now
from utils.errors import NotFoundError
from utils.helpers import calculate_percentage


def summary_report():
    now = utc_now()
    by_status = Task.count_by_status()
    by_priority = Task.count_by_priority()

    overdue_tasks = [{
        'id': task.id,
        'title': task.title,
        'due_date': str(task.due_date),
        'days_overdue': (now - task.due_date).days,
    } for task in Task.list_overdue(now)]

    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    counts_by_user = Task.count_by_user()
    user_productivity = []
    for user in User.list_all():
        total, completed = counts_by_user.get(user.id, (0, 0))
        user_productivity.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': calculate_percentage(completed, total),
        })

    return {
        'generated_at': str(now),
        'overview': {
            'total_tasks': Task.count(),
            'total_users': User.count(),
            'total_categories': Category.count(),
        },
        'tasks_by_status': {status: by_status.get(status, 0) for status in VALID_STATUSES},
        'tasks_by_priority': {label: by_priority.get(level, 0) for level, label in PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': overdue_tasks,
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count_created_since(since),
            'tasks_completed_last_7_days': Task.count_done_since(since),
        },
        'user_productivity': user_productivity,
    }


def user_report(user_id):
    user = User.get(user_id)
    if user is None:
        raise NotFoundError('Usuário não encontrado')

    tasks = Task.list_by_user(user_id)
    now = utc_now()
    status_counts = {status: 0 for status in VALID_STATUSES}
    for task in tasks:
        if task.status in status_counts:
            status_counts[task.status] += 1
    done = status_counts[STATUS_DONE]

    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': len(tasks),
            'done': done,
            'pending': status_counts[STATUS_PENDING],
            'in_progress': status_counts[STATUS_IN_PROGRESS],
            'cancelled': status_counts[STATUS_CANCELLED],
            'overdue': sum(1 for task in tasks if task.is_overdue(now)),
            'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
            'completion_rate': calculate_percentage(done, len(tasks)),
        },
    }
