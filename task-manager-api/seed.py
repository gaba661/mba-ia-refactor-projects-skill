"""Script para popular o banco com dados iniciais (uma única transação)."""
from datetime import timedelta

from app import app
from database import db
from models.category import Category
from models.task import Task
from models.user import User
from utils.dates import utc_now


def _build_users():
    users = []
    for name, email, password, role in (
        ('João Silva', 'joao@email.com', '1234', 'admin'),
        ('Maria Santos', 'maria@email.com', 'abcd', 'user'),
        ('Pedro Oliveira', 'pedro@email.com', 'pass', 'manager'),
    ):
        user = User(name=name, email=email, role=role)
        user.set_password(password)
        users.append(user)
    return users


def _build_categories():
    return [
        Category(name='Backend', description='Tarefas de backend', color='#3498db'),
        Category(name='Frontend', description='Tarefas de frontend', color='#2ecc71'),
        Category(name='DevOps', description='Tarefas de infraestrutura', color='#e74c3c'),
        Category(name='Bug', description='Correção de bugs', color='#e67e22'),
    ]


def _build_tasks(users, categories):
    joao, maria, pedro = users
    backend, frontend, devops, bug = categories
    now = utc_now()
    tasks_data = [
        {'title': 'Implementar autenticação JWT', 'description': 'Adicionar autenticação real com JWT', 'status': 'pending', 'priority': 1, 'user': joao, 'category': backend, 'due_date': now - timedelta(days=3)},
        {'title': 'Criar tela de login', 'description': 'Tela de login responsiva', 'status': 'in_progress', 'priority': 2, 'user': maria, 'category': frontend, 'due_date': now + timedelta(days=5)},
        {'title': 'Configurar CI/CD', 'description': 'Pipeline com GitHub Actions', 'status': 'done', 'priority': 2, 'user': pedro, 'category': devops, 'tags': 'devops,ci,github'},
        {'title': 'Corrigir bug no filtro de busca', 'description': 'Filtro não funciona com caracteres especiais', 'status': 'pending', 'priority': 1, 'user': joao, 'category': bug, 'due_date': now - timedelta(days=1)},
        {'title': 'Adicionar paginação na API', 'description': 'Endpoints retornam todos os registros', 'status': 'pending', 'priority': 3, 'user': joao, 'category': backend, 'due_date': now + timedelta(days=10)},
        {'title': 'Escrever testes unitários', 'description': 'Cobertura mínima de 80%', 'status': 'pending', 'priority': 2, 'user': maria, 'category': backend},
        {'title': 'Documentar API com Swagger', 'description': 'Gerar documentação automática', 'status': 'cancelled', 'priority': 4, 'user': pedro, 'category': backend},
        {'title': 'Refatorar models', 'description': 'Melhorar organização dos models', 'status': 'in_progress', 'priority': 3, 'user': maria, 'category': backend, 'tags': 'refactor,tech-debt'},
        {'title': 'Configurar monitoramento', 'description': 'Prometheus + Grafana', 'status': 'pending', 'priority': 4, 'user': pedro, 'category': devops, 'due_date': now + timedelta(days=20)},
        {'title': 'Melhorar validações de input', 'description': 'Usar marshmallow ou pydantic', 'status': 'pending', 'priority': 3, 'user': joao, 'category': backend, 'tags': 'improvement,validation'},
    ]
    return [
        Task(title=data['title'], description=data['description'], status=data['status'],
             priority=data['priority'], user_id=data['user'].id, category_id=data['category'].id,
             due_date=data.get('due_date'), tags=data.get('tags'))
        for data in tasks_data
    ]


def seed_data():
    with app.app_context():
        try:
            Task.delete_all()
            User.delete_all()
            Category.delete_all()

            users = _build_users()
            categories = _build_categories()
            db.session.add_all(users + categories)
            db.session.flush()  # gera os ids sem confirmar a transação

            db.session.add_all(_build_tasks(users, categories))
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise

        print("Seed concluído com sucesso!")
        print(f"  {User.count_all()} usuários")
        print(f"  {Category.count_all()} categorias")
        print(f"  {Task.count_all()} tasks")


if __name__ == '__main__':
    seed_data()
