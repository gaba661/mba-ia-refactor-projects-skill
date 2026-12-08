"""Estatísticas e relatórios (regras de agregação, consultas agrupadas)."""
from datetime import timedelta

from models.category import Category
from models.task import Task
from models.user import User
from utils.constants import (
    HIGH_PRIORITY_MAX, PRIORITY_LABELS, RECENT_ACTIVITY_DAYS,
    STATUS_CANCELLED, STATUS_DONE, STATUS_IN_PROGRESS, STATUS_PENDING,
)
from utils.dates import utc_now


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * 100, 2)


def _status_counts():
    counts = Task.count_by_status()
    return {status: counts.get(status, 0)
            for status in (STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_DONE, STATUS_CANCELLED)}


def task_stats():
    now = utc_now()
    total = Task.count_all()
    by_status = _status_counts()
    return {
        'total': total,
        **by_status,
        'overdue': Task.count_overdue(now),
        'completion_rate': calculate_percentage(by_status[STATUS_DONE], total),
    }


def summary_report():
    now = utc_now()
    since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
    by_priority = Task.count_by_priority()
    overdue_tasks = Task.list_overdue(now)
    totals_by_user = Task.totals_by_user()

    user_productivity = []
    for user in User.list_all():
        total, completed = totals_by_user.get(user.id, (0, 0))
        user_productivity.append({
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': calculate_percentage(completed, total),
        })

    return {
        'generated_at': str(utc_now()),
        'overview': {
            'total_tasks': Task.count_all(),
            'total_users': User.count_all(),
            'total_categories': Category.count_all(),
        },
        'tasks_by_status': _status_counts(),
        'tasks_by_priority': {label: by_priority.get(priority, 0) for priority, label in PRIORITY_LABELS.items()},
        'overdue': {
            'count': len(overdue_tasks),
            'tasks': [{
                'id': task.id,
                'title': task.title,
                'due_date': str(task.due_date),
                'days_overdue': (now - task.due_date).days,
            } for task in overdue_tasks],
        },
        'recent_activity': {
            'tasks_created_last_7_days': Task.count_created_since(since),
            'tasks_completed_last_7_days': Task.count_done_since(since),
        },
        'user_productivity': user_productivity,
    }


def user_report(user):
    now = utc_now()
    tasks = Task.list_by_user(user.id)
    counts = {status: 0 for status in (STATUS_DONE, STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_CANCELLED)}
    for task in tasks:
        if task.status in counts:
            counts[task.status] += 1
    total = len(tasks)
    return {
        'user': {'id': user.id, 'name': user.name, 'email': user.email},
        'statistics': {
            'total_tasks': total,
            'done': counts[STATUS_DONE],
            'pending': counts[STATUS_PENDING],
            'in_progress': counts[STATUS_IN_PROGRESS],
            'cancelled': counts[STATUS_CANCELLED],
            'overdue': sum(1 for task in tasks if task.is_overdue(now)),
            'high_priority': sum(1 for task in tasks if task.priority is not None and task.priority <= HIGH_PRIORITY_MAX),
            'completion_rate': calculate_percentage(counts[STATUS_DONE], total),
        },
    }
