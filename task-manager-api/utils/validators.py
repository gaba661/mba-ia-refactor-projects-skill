"""Validação de entrada por entidade (um validador compartilhado por create e update)."""
from utils.constants import (
    DEFAULT_COLOR, DEFAULT_PRIORITY, DEFAULT_ROLE, DEFAULT_STATUS, EMAIL_PATTERN,
    MAX_PRIORITY, MAX_TITLE_LENGTH, MIN_PASSWORD_LENGTH, MIN_PRIORITY, MIN_TITLE_LENGTH,
    TASK_STATUSES, USER_ROLES,
)
from utils.dates import parse_date
from utils.errors import ValidationError


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _optional_str(value, message):
    if value is not None and not isinstance(value, str):
        raise ValidationError(message)
    return value


# ---- tasks -----------------------------------------------------------------

def _check_title(title):
    if not isinstance(title, str):
        raise ValidationError("Título inválido")
    if len(title) < MIN_TITLE_LENGTH:
        raise ValidationError("Título muito curto")
    if len(title) > MAX_TITLE_LENGTH:
        raise ValidationError("Título muito longo")
    return title


def _check_status(status):
    if not isinstance(status, str) or status not in TASK_STATUSES:
        raise ValidationError("Status inválido")
    return status


def _check_priority(priority):
    if not _is_int(priority) or not MIN_PRIORITY <= priority <= MAX_PRIORITY:
        raise ValidationError("Prioridade deve ser entre 1 e 5")
    return priority


def _parse_due_date(value, message):
    parsed = parse_date(value) if isinstance(value, str) else None
    if parsed is None:
        raise ValidationError(message)
    return parsed


def _normalize_tags(tags):
    if isinstance(tags, list):
        if not all(isinstance(tag, str) for tag in tags):
            raise ValidationError("Tags inválidas")
        return ",".join(tags)
    if tags is None or isinstance(tags, str):
        return tags
    raise ValidationError("Tags inválidas")


def validate_task_create(data):
    title = data.get("title")
    if not title:
        raise ValidationError("Título é obrigatório")
    due_date = data.get("due_date")
    tags = data.get("tags")
    return {
        "title": _check_title(title),
        "description": _optional_str(data.get("description", ""), "Descrição inválida"),
        "status": _check_status(data.get("status", DEFAULT_STATUS)),
        "priority": _check_priority(data.get("priority", DEFAULT_PRIORITY)),
        "user_id": data.get("user_id"),
        "category_id": data.get("category_id"),
        "due_date": _parse_due_date(due_date, "Formato de data inválido. Use YYYY-MM-DD") if due_date else None,
        "tags": _normalize_tags(tags) if tags else None,
    }


def validate_task_update(data):
    changes = {}
    if "title" in data:
        changes["title"] = _check_title(data["title"])
    if "description" in data:
        changes["description"] = _optional_str(data["description"], "Descrição inválida")
    if "status" in data:
        changes["status"] = _check_status(data["status"])
    if "priority" in data:
        changes["priority"] = _check_priority(data["priority"])
    if "user_id" in data:
        changes["user_id"] = data["user_id"]
    if "category_id" in data:
        changes["category_id"] = data["category_id"]
    if "due_date" in data:
        due_date = data["due_date"]
        changes["due_date"] = _parse_due_date(due_date, "Formato de data inválido") if due_date else None
    if "tags" in data:
        changes["tags"] = _normalize_tags(data["tags"])
    return changes


# ---- users -----------------------------------------------------------------

def _check_email(email):
    if not isinstance(email, str) or not EMAIL_PATTERN.match(email):
        raise ValidationError("Email inválido")
    return email


def validate_role(role):
    if not isinstance(role, str) or role not in USER_ROLES:
        raise ValidationError("Role inválido")
    return role


def validate_user_create(data):
    name, email, password = data.get("name"), data.get("email"), data.get("password")
    if not name:
        raise ValidationError("Nome é obrigatório")
    if not email:
        raise ValidationError("Email é obrigatório")
    if not password:
        raise ValidationError("Senha é obrigatória")
    if not isinstance(name, str):
        raise ValidationError("Nome inválido")
    if not isinstance(password, str):
        raise ValidationError("Senha inválida")
    _check_email(email)
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError("Senha deve ter no mínimo 4 caracteres")
    return {"name": name, "email": email, "password": password, "role": data.get("role", DEFAULT_ROLE)}


def validate_user_update(data, allow_privileged_fields):
    """Campos 'role' e 'active' só são considerados quando quem chama é admin."""
    changes = {}
    if "name" in data:
        if not isinstance(data["name"], str):
            raise ValidationError("Nome inválido")
        changes["name"] = data["name"]
    if "email" in data:
        changes["email"] = _check_email(data["email"])
    if "password" in data:
        password = data["password"]
        if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
            raise ValidationError("Senha muito curta")
        changes["password"] = password
    if allow_privileged_fields:
        if "role" in data:
            changes["role"] = validate_role(data["role"])
        if "active" in data:
            if not isinstance(data["active"], bool):
                raise ValidationError("Campo active inválido")
            changes["active"] = data["active"]
    return changes


def validate_login(data):
    email, password = data.get("email"), data.get("password")
    if not email or not password or not isinstance(email, str) or not isinstance(password, str):
        raise ValidationError("Email e senha são obrigatórios")
    return email, password


# ---- categories ------------------------------------------------------------

def validate_category_create(data):
    name = data.get("name")
    if not name:
        raise ValidationError("Nome é obrigatório")
    if not isinstance(name, str):
        raise ValidationError("Nome inválido")
    return {
        "name": name,
        "description": _optional_str(data.get("description", ""), "Descrição inválida"),
        "color": _optional_str(data.get("color", DEFAULT_COLOR), "Cor inválida"),
    }


def validate_category_update(data):
    changes = {}
    if "name" in data:
        if not isinstance(data["name"], str):
            raise ValidationError("Nome inválido")
        changes["name"] = data["name"]
    if "description" in data:
        changes["description"] = _optional_str(data["description"], "Descrição inválida")
    if "color" in data:
        changes["color"] = _optional_str(data["color"], "Cor inválida")
    return changes


# ---- query string ----------------------------------------------------------

def parse_optional_int(value, message):
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationError(message)
