from sqlalchemy.orm import joinedload

from database import db
from utils.constants import CLOSED_STATUSES, DEFAULT_PRIORITY, DEFAULT_STATUS, STATUS_DONE
from utils.dates import utc_now


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    # ---- regras da entidade -------------------------------------------------

    def is_overdue(self, now=None):
        if not self.due_date or self.status in CLOSED_STATUSES:
            return False
        return self.due_date < (now or utc_now())

    # ---- serialização -------------------------------------------------------

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'tags': self.tags.split(',') if self.tags else [],
        }

    def to_detail_dict(self, now=None):
        data = self.to_dict()
        data['overdue'] = self.is_overdue(now)
        return data

    def to_list_dict(self, now=None):
        data = self.to_detail_dict(now)
        data['user_name'] = self.user.name if self.user else None
        data['category_name'] = self.category.name if self.category else None
        return data

    def to_user_task_dict(self, now=None):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': str(self.created_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'overdue': self.is_overdue(now),
        }

    # ---- acesso a dados -----------------------------------------------------

    @classmethod
    def _overdue_clause(cls, now):
        return db.and_(cls.due_date.isnot(None), cls.due_date < now, cls.status.notin_(CLOSED_STATUSES))

    @classmethod
    def _scalars(cls, stmt):
        return db.session.execute(stmt).scalars().all()

    @classmethod
    def find_by_id(cls, task_id):
        return db.session.get(cls, task_id)

    @classmethod
    def list_with_relations(cls):
        stmt = db.select(cls).options(joinedload(cls.user), joinedload(cls.category)).order_by(cls.id)
        return cls._scalars(stmt)

    @classmethod
    def list_by_user(cls, user_id):
        return cls._scalars(db.select(cls).filter_by(user_id=user_id).order_by(cls.id))

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        stmt = db.select(cls)
        if text:
            pattern = f'%{text}%'
            stmt = stmt.where(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            stmt = stmt.where(cls.status == status)
        if priority is not None:
            stmt = stmt.where(cls.priority == priority)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return cls._scalars(stmt.order_by(cls.id))

    @classmethod
    def list_overdue(cls, now):
        return cls._scalars(db.select(cls).where(cls._overdue_clause(now)).order_by(cls.id))

    @classmethod
    def count_all(cls):
        return db.session.execute(db.select(db.func.count(cls.id))).scalar_one()

    @classmethod
    def count_overdue(cls, now):
        return db.session.execute(db.select(db.func.count(cls.id)).where(cls._overdue_clause(now))).scalar_one()

    @classmethod
    def _count_grouped(cls, column):
        rows = db.session.execute(db.select(column, db.func.count(cls.id)).group_by(column)).all()
        return {key: count for key, count in rows}

    @classmethod
    def count_by_status(cls):
        return cls._count_grouped(cls.status)

    @classmethod
    def count_by_priority(cls):
        return cls._count_grouped(cls.priority)

    @classmethod
    def count_by_category(cls):
        return cls._count_grouped(cls.category_id)

    @classmethod
    def count_created_since(cls, since):
        return db.session.execute(db.select(db.func.count(cls.id)).where(cls.created_at >= since)).scalar_one()

    @classmethod
    def count_done_since(cls, since):
        stmt = db.select(db.func.count(cls.id)).where(cls.status == STATUS_DONE, cls.updated_at >= since)
        return db.session.execute(stmt).scalar_one()

    @classmethod
    def totals_by_user(cls):
        """{user_id: (total de tasks, tasks concluídas)} em uma única consulta."""
        done = db.func.sum(db.case((cls.status == STATUS_DONE, 1), else_=0))
        rows = db.session.execute(
            db.select(cls.user_id, db.func.count(cls.id), done).group_by(cls.user_id)
        ).all()
        return {user_id: (total, int(done_count or 0)) for user_id, total, done_count in rows}

    @classmethod
    def delete_all(cls):
        db.session.execute(db.delete(cls))
