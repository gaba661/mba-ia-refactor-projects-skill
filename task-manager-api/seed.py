"""Script para popular o banco com dados iniciais"""
from datetime import timedelta

from app import app
from database import db
from models.category import Category
from models.task import Task
from models.user import User
from utils.dates import utc_now

USERS = [
    {'name': 'João Silva', 'email': 'joao@email.com', 'password': '1234', 'role': 'admin'},
    {'name': 'Maria Santos', 'email': 'maria@email.com', 'password': 'abcd', 'role': 'user'},
    {'name': 'Pedro Oliveira', 'email': 'pedro@email.com', 'password': 'pass', 'role': 'manager'},
]

CATEGORIES = [
    {'name': 'Backend', 'description': 'Tarefas de backend', 'color': '#3498db'},
    {'name': 'Frontend', 'description': 'Tarefas de frontend', 'color': '#2ecc71'},
    {'name': 'DevOps', 'description': 'Tarefas de infraestrutura', 'color': '#e74c3c'},
    {'name': 'Bug', 'description': 'Correção de bugs', 'color': '#e67e22'},
]

# user/category referenciam os registros acima pelo e-mail/nome; due_in_days relativo a agora
TASKS = [
    {'title': 'Implementar autenticação JWT', 'description': 'Adicionar autenticação real com JWT', 'status': 'pending', 'priority': 1, 'user': 'joao@email.com', 'category': 'Backend', 'due_in_days': -3},
    {'title': 'Criar tela de login', 'description': 'Tela de login responsiva', 'status': 'in_progress', 'priority': 2, 'user': 'maria@email.com', 'category': 'Frontend', 'due_in_days': 5},
    {'title': 'Configurar CI/CD', 'description': 'Pipeline com GitHub Actions', 'status': 'done', 'priority': 2, 'user': 'pedro@email.com', 'category': 'DevOps', 'tags': 'devops,ci,github'},
    {'title': 'Corrigir bug no filtro de busca', 'description': 'Filtro não funciona com caracteres especiais', 'status': 'pending', 'priority': 1, 'user': 'joao@email.com', 'category': 'Bug', 'due_in_days': -1},
    {'title': 'Adicionar paginação na API', 'description': 'Endpoints retornam todos os registros', 'status': 'pending', 'priority': 3, 'user': 'joao@email.com', 'category': 'Backend', 'due_in_days': 10},
    {'title': 'Escrever testes unitários', 'description': 'Cobertura mínima de 80%', 'status': 'pending', 'priority': 2, 'user': 'maria@email.com', 'category': 'Backend'},
    {'title': 'Documentar API com Swagger', 'description': 'Gerar documentação automática', 'status': 'cancelled', 'priority': 4, 'user': 'pedro@email.com', 'category': 'Backend'},
    {'title': 'Refatorar models', 'description': 'Melhorar organização dos models', 'status': 'in_progress', 'priority': 3, 'user': 'maria@email.com', 'category': 'Backend', 'tags': 'refactor,tech-debt'},
    {'title': 'Configurar monitoramento', 'description': 'Prometheus + Grafana', 'status': 'pending', 'priority': 4, 'user': 'pedro@email.com', 'category': 'DevOps', 'due_in_days': 20},
    {'title': 'Melhorar validações de input', 'description': 'Usar marshmallow ou pydantic', 'status': 'pending', 'priority': 3, 'user': 'joao@email.com', 'category': 'Backend', 'tags': 'improvement,validation'},
]


def seed_data():
    with app.app_context():
        for model in (Task, User, Category):
            db.session.execute(db.delete(model))
        db.session.commit()

        users_by_email = {}
        for spec in USERS:
            user = User(name=spec['name'], email=spec['email'], role=spec['role'])
            user.set_password(spec['password'])
            db.session.add(user)
            users_by_email[spec['email']] = user

        categories_by_name = {}
        for spec in CATEGORIES:
            category = Category(**spec)
            db.session.add(category)
            categories_by_name[spec['name']] = category
        db.session.flush()

        now = utc_now()
        for spec in TASKS:
            task = Task(
                title=spec['title'],
                description=spec['description'],
                status=spec['status'],
                priority=spec['priority'],
                user_id=users_by_email[spec['user']].id,
                category_id=categories_by_name[spec['category']].id,
                tags=spec.get('tags'),
            )
            if 'due_in_days' in spec:
                task.due_date = now + timedelta(days=spec['due_in_days'])
            db.session.add(task)
        db.session.commit()

        print("Seed concluído com sucesso!")
        print(f"  {User.count()} usuários")
        print(f"  {Category.count()} categorias")
        print(f"  {Task.count()} tasks")


if __name__ == '__main__':
    seed_data()
