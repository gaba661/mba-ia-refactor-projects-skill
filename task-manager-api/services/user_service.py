"""Fluxos de usuários: cadastro, edição, remoção e login."""
import logging

from database import db
from models.task import Task
from models.user import User
from utils.errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError

logger = logging.getLogger(__name__)

USER_NOT_FOUND = 'Usuário não encontrado'
EMAIL_TAKEN = 'Email já cadastrado'
INVALID_CREDENTIALS = 'Credenciais inválidas'


def get_user_or_404(user_id):
    user = User.get(user_id)
    if user is None:
        raise NotFoundError(USER_NOT_FOUND)
    return user


def list_users():
    task_counts = Task.count_by_user()
    result = []
    for user in User.list_all():
        data = user.to_dict()
        data['task_count'] = task_counts.get(user.id, (0, 0))[0]
        result.append(data)
    return result


def get_user_with_tasks(user_id):
    user = get_user_or_404(user_id)
    data = user.to_dict()
    data['tasks'] = [task.to_dict() for task in Task.list_by_user(user_id)]
    return data


def list_user_tasks(user_id):
    get_user_or_404(user_id)
    return [task.to_summary_dict() for task in Task.list_by_user(user_id)]


def create_user(fields):
    if User.find_by_email(fields['email']):
        raise ConflictError(EMAIL_TAKEN)
    user = User(name=fields['name'], email=fields['email'], role=fields['role'])
    user.set_password(fields['password'])
    db.session.add(user)
    db.session.commit()
    logger.info('Usuário criado: id=%s', user.id)
    return user


def update_user(user_id, fields):
    user = get_user_or_404(user_id)
    if 'email' in fields:
        existing = User.find_by_email(fields['email'])
        if existing and existing.id != user_id:
            raise ConflictError(EMAIL_TAKEN)
    password = fields.pop('password', None)
    for name, value in fields.items():
        setattr(user, name, value)
    if password is not None:
        user.set_password(password)
    db.session.commit()
    return user


def delete_user(user_id):
    """Remove o usuário e suas tasks numa única transação."""
    user = get_user_or_404(user_id)
    for task in Task.list_by_user(user_id):
        db.session.delete(task)
    db.session.delete(user)
    db.session.commit()
    logger.info('Usuário deletado: id=%s', user_id)


def authenticate(email, password):
    user = User.find_by_email(email)
    if user is None or not user.check_password(password):
        raise UnauthorizedError(INVALID_CREDENTIALS)
    if not user.active:
        raise ForbiddenError('Usuário inativo')
    if user.has_legacy_password:
        user.set_password(password)  # migra o hash MD5 legado
        db.session.commit()
    return user
