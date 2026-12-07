"""Validadores de entrada: um por entidade, compartilhados por create e update.

Cada função recebe o corpo JSON bruto e devolve um dicionário limpo
ou levanta ValidationError com a mesma mensagem que a API já usava.
"""
import re

from utils.constants import (
    DEFAULT_COLOR, DEFAULT_PRIORITY, EMAIL_REGEX, MAX_PRIORITY, MAX_TITLE_LENGTH,
    MIN_PASSWORD_LENGTH, MIN_PRIORITY, MIN_TITLE_LENGTH, STATUS_PENDING, VALID_ROLES,
    VALID_STATUSES,
)
from utils.dates import parse_date
from utils.errors import ValidationError

INVALID_DATA = 'Dados inválidos'


def require_body(data, allow_empty=False):
    if not isinstance(data, dict) or (not data and not allow_empty):
        raise ValidationError(INVALID_DATA)
    return data


def is_valid_email(email):
    return isinstance(email, str) and re.match(EMAIL_REGEX, email) is not None


def parse_int(value, message):
    """Aceita int ou string numérica; bool e demais tipos são inválidos."""
    if isinstance(value, bool):
        raise ValidationError(message)
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value)
    raise ValidationError(message)


def _optional_str(value, message):
    if value is not None and not isinstance(value, str):
        raise ValidationError(message)
    return value


# ---------- tasks ----------

def _title(value):
    if not isinstance(value, str):
        raise ValidationError('Título inválido')
    if len(value) < MIN_TITLE_LENGTH:
        raise ValidationError('Título muito curto')
    if len(value) > MAX_TITLE_LENGTH:
        raise ValidationError('Título muito longo')
    return value


def _status(value):
    if value not in VALID_STATUSES:
        raise ValidationError('Status inválido')
    return value


def _priority(value):
    if isinstance(value, bool) or not isinstance(value, int) or not MIN_PRIORITY <= value <= MAX_PRIORITY:
        raise ValidationError('Prioridade deve ser entre 1 e 5')
    return value


def _fk(value, message):
    return parse_int(value, message) if value else value


def _tags(value):
    if isinstance(value, list):
        if not all(isinstance(tag, str) for tag in value):
            raise ValidationError('Tags inválidas')
        return ','.join(value)
    return _optional_str(value, 'Tags inválidas')


def validate_task_create(data):
    require_body(data)
    title = data.get('title')
    if not title:
        raise ValidationError('Título é obrigatório')

    cleaned = {
        'title': _title(title),
        'description': _optional_str(data.get('description', ''), 'Descrição inválida'),
        'status': _status(data.get('status', STATUS_PENDING)),
        'priority': _priority(data.get('priority', DEFAULT_PRIORITY)),
        'user_id': _fk(data.get('user_id'), 'user_id inválido'),
        'category_id': _fk(data.get('category_id'), 'category_id inválido'),
        'due_date': None,
        'tags': None,
    }
    if data.get('due_date'):
        cleaned['due_date'] = parse_date(data['due_date'])
        if cleaned['due_date'] is None:
            raise ValidationError('Formato de data inválido. Use YYYY-MM-DD')
    if data.get('tags'):
        cleaned['tags'] = _tags(data['tags'])
    return cleaned


def validate_task_update(data):
    require_body(data)
    cleaned = {}
    if 'title' in data:
        cleaned['title'] = _title(data['title'])
    if 'description' in data:
        cleaned['description'] = _optional_str(data['description'], 'Descrição inválida')
    if 'status' in data:
        cleaned['status'] = _status(data['status'])
    if 'priority' in data:
        cleaned['priority'] = _priority(data['priority'])
    if 'user_id' in data:
        cleaned['user_id'] = _fk(data['user_id'], 'user_id inválido')
    if 'category_id' in data:
        cleaned['category_id'] = _fk(data['category_id'], 'category_id inválido')
    if 'due_date' in data:
        cleaned['due_date'] = None
        if data['due_date']:
            cleaned['due_date'] = parse_date(data['due_date'])
            if cleaned['due_date'] is None:
                raise ValidationError('Formato de data inválido')
    if 'tags' in data:
        cleaned['tags'] = _tags(data['tags'])
    return cleaned


def validate_task_search(args):
    cleaned = {'query': args.get('q', ''), 'status': args.get('status', '')}
    priority = args.get('priority', '')
    user_id = args.get('user_id', '')
    cleaned['priority'] = parse_int(priority, 'Prioridade inválida') if priority else None
    cleaned['user_id'] = parse_int(user_id, 'user_id inválido') if user_id else None
    return cleaned


# ---------- users ----------

def _email(value):
    if not is_valid_email(value):
        raise ValidationError('Email inválido')
    return value


def _role(value):
    if value not in VALID_ROLES:
        raise ValidationError('Role inválido')
    return value


def _name(value):
    if not isinstance(value, str):
        raise ValidationError('Nome inválido')
    return value


def validate_user_create(data):
    require_body(data)
    name, email, password = data.get('name'), data.get('email'), data.get('password')
    if not name:
        raise ValidationError('Nome é obrigatório')
    if not email:
        raise ValidationError('Email é obrigatório')
    if not password:
        raise ValidationError('Senha é obrigatória')
    _email(email)
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError('Senha deve ter no mínimo 4 caracteres')
    return {
        'name': _name(name),
        'email': email,
        'password': password,
        'role': _role(data.get('role', 'user')),
    }


def validate_user_update(data):
    require_body(data)
    cleaned = {}
    if 'name' in data:
        cleaned['name'] = _name(data['name'])
    if 'email' in data:
        cleaned['email'] = _email(data['email'])
    if 'password' in data:
        if not isinstance(data['password'], str) or len(data['password']) < MIN_PASSWORD_LENGTH:
            raise ValidationError('Senha muito curta')
        cleaned['password'] = data['password']
    if 'role' in data:
        cleaned['role'] = _role(data['role'])
    if 'active' in data:
        if not isinstance(data['active'], bool):
            raise ValidationError('Campo active inválido')
        cleaned['active'] = data['active']
    return cleaned


def validate_login(data):
    require_body(data)
    email, password = data.get('email'), data.get('password')
    if not email or not password or not isinstance(email, str) or not isinstance(password, str):
        raise ValidationError('Email e senha são obrigatórios')
    return email, password


# ---------- categories ----------

def validate_category_create(data):
    require_body(data)
    name = data.get('name')
    if not name:
        raise ValidationError('Nome é obrigatório')
    return {
        'name': _name(name),
        'description': _optional_str(data.get('description', ''), 'Descrição inválida'),
        'color': _optional_str(data.get('color', DEFAULT_COLOR), 'Cor inválida'),
    }


def validate_category_update(data):
    require_body(data, allow_empty=True)
    cleaned = {}
    if 'name' in data:
        cleaned['name'] = _name(data['name'])
    if 'description' in data:
        cleaned['description'] = _optional_str(data['description'], 'Descrição inválida')
    if 'color' in data:
        cleaned['color'] = _optional_str(data['color'], 'Cor inválida')
    return cleaned
