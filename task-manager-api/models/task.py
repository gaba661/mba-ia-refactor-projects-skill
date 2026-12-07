from sqlalchemy import case, func
from sqlalchemy.orm import joinedload

from database import db
from utils.constants import CLOSED_STATUSES, STATUS_DONE
from utils.dates import utc_now


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default='pending')
    priority = db.Column(db.Integer, default=3)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    # ---------- regras da entidade ----------

    def is_overdue(self, now=None):
        if not self.due_date or self.status in CLOSED_STATUSES:
            return False
        return self.due_date < (now or utc_now())

    # ---------- serialização ----------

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

    def to_dict_with_overdue(self):
        data = self.to_dict()
        data['overdue'] = self.is_overdue()
        return data

    def to_summary_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': str(self.created_at),
            'due_date': str(self.due_date) if self.due_date else None,
            'overdue': self.is_overdue(),
        }

    # ---------- acesso a dados ----------

    @classmethod
    def get(cls, task_id):
        return db.session.get(cls, task_id)

    @classmethod
    def list_with_relations(cls):
        stmt = (db.select(cls)
                .options(joinedload(cls.user), joinedload(cls.category))
                .order_by(cls.id))
        return db.session.execute(stmt).scalars().all()

    @classmethod
    def list_by_user(cls, user_id):
        stmt = db.select(cls).filter_by(user_id=user_id).order_by(cls.id)
        return db.session.execute(stmt).scalars().all()

    @classmethod
    def search(cls, query='', status='', priority=None, user_id=None):
        stmt = db.select(cls)
        if query:
            stmt = stmt.where(db.or_(cls.title.like(f'%{query}%'),
                                     cls.description.like(f'%{query}%')))
        if status:
            stmt = stmt.where(cls.status == status)
        if priority is not None:
            stmt = stmt.where(cls.priority == priority)
        if user_id is not None:
            stmt = stmt.where(cls.user_id == user_id)
        return db.session.execute(stmt.order_by(cls.id)).scalars().all()

    @classmethod
    def count(cls):
        return db.session.scalar(db.select(func.count(cls.id)))

    @classmethod
    def _counts_by(cls, column):
        stmt = db.select(column, func.count(cls.id)).group_by(column)
        return dict(db.session.execute(stmt).all())

    @classmethod
    def count_by_status(cls):
        return cls._counts_by(cls.status)

    @classmethod
    def count_by_priority(cls):
        return cls._counts_by(cls.priority)

    @classmethod
    def count_by_category(cls):
        return cls._counts_by(cls.category_id)

    @classmethod
    def count_by_user(cls):
        """{user_id: (total, concluídas)} numa única query."""
        done = func.sum(case((cls.status == STATUS_DONE, 1), else_=0))
        stmt = db.select(cls.user_id, func.count(cls.id), done).group_by(cls.user_id)
        return {user_id: (total, completed or 0)
                for user_id, total, completed in db.session.execute(stmt).all()}

    @classmethod
    def _overdue_filter(cls, now):
        return (cls.due_date.is_not(None), cls.due_date < now, cls.status.not_in(CLOSED_STATUSES))

    @classmethod
    def list_overdue(cls, now):
        stmt = db.select(cls).where(*cls._overdue_filter(now)).order_by(cls.id)
        return db.session.execute(stmt).scalars().all()

    @classmethod
    def count_overdue(cls, now):
        return db.session.scalar(db.select(func.count(cls.id)).where(*cls._overdue_filter(now)))

    @classmethod
    def count_created_since(cls, since):
        return db.session.scalar(db.select(func.count(cls.id)).where(cls.created_at >= since))

    @classmethod
    def count_done_since(cls, since):
        stmt = db.select(func.count(cls.id)).where(cls.status == STATUS_DONE, cls.updated_at >= since)
        return db.session.scalar(stmt)
