"""Fluxos de usuários: cadastro, atualização, exclusão em cascata e autenticação."""
import logging

from database import db
from models.task import Task
from models.user import User
from utils.constants import DEFAULT_ROLE
from utils.errors import ConflictError, ForbiddenError, NotFoundError, UnauthorizedError
from utils.validators import validate_role

logger = logging.getLogger(__name__)


def get_user(user_id):
    user = User.find_by_id(user_id)
    if user is None:
        raise NotFoundError('Usuário não encontrado')
    return user


def list_users_with_task_count():
    totals = Task.totals_by_user()
    return [(user, totals.get(user.id, (0, 0))[0]) for user in User.list_all()]


def list_user_tasks(user_id):
    return Task.list_by_user(user_id)


def _ensure_email_available(email, current_user_id=None):
    existing = User.find_by_email(email)
    if existing is not None and existing.id != current_user_id:
        raise ConflictError('Email já cadastrado')


def create_user(data, caller_is_admin):
    _ensure_email_available(data['email'])
    # Só um admin escolhe o papel; auto-cadastro sempre recebe o papel padrão.
    role = validate_role(data['role']) if caller_is_admin else DEFAULT_ROLE
    user = User(name=data['name'], email=data['email'], role=role)
    user.set_password(data['password'])
    db.session.add(user)
    db.session.commit()
    logger.info('Usuário criado: id=%s', user.id)
    return user


def update_user(user, changes):
    if 'email' in changes:
        _ensure_email_available(changes['email'], current_user_id=user.id)
    password = changes.pop('password', None)
    for field, value in changes.items():
        setattr(user, field, value)
    if password is not None:
        user.set_password(password)
    db.session.commit()
    return user


def delete_user(user):
    """Remove o usuário e suas tasks na mesma transação."""
    user_id = user.id
    for task in Task.list_by_user(user_id):
        db.session.delete(task)
    db.session.delete(user)
    db.session.commit()
    logger.info('Usuário deletado: id=%s', user_id)


def authenticate(email, password):
    user = User.find_by_email(email)
    if user is None or not user.check_password(password):
        raise UnauthorizedError('Credenciais inválidas')
    if not user.active:
        raise ForbiddenError('Usuário inativo')
    if user.has_legacy_password_hash():
        user.set_password(password)  # migra o hash MD5 legado no primeiro login
        db.session.commit()
    return user
