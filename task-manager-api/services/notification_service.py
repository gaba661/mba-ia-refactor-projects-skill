"""Notificações por e-mail. Configuração SMTP injetada (vinda de Config), nunca literal no código."""
import logging
import smtplib
from collections import deque

from utils.dates import utc_now

logger = logging.getLogger(__name__)

MAX_STORED_NOTIFICATIONS = 1000


class NotificationService:
    def __init__(self, smtp_host, smtp_port, smtp_user, smtp_password):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.notifications = deque(maxlen=MAX_STORED_NOTIFICATIONS)

    @classmethod
    def from_config(cls, config):
        return cls(config['SMTP_HOST'], config['SMTP_PORT'], config['SMTP_USER'], config['SMTP_PASSWORD'])

    def send_email(self, to, subject, body):
        if not self.smtp_host:
            logger.warning('SMTP não configurado; e-mail não enviado')
            return False
        try:
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                if self.smtp_user:
                    server.login(self.smtp_user, self.smtp_password)
                server.sendmail(self.smtp_user, to, f"Subject: {subject}\n\n{body}")
            logger.info('E-mail enviado (assunto: %s)', subject)
            return True
        except (smtplib.SMTPException, OSError):
            logger.exception('Falha ao enviar e-mail')
            return False

    def notify_task_assigned(self, user, task):
        subject = f"Nova task atribuída: {task.title}"
        body = (f"Olá {user.name},\n\nA task '{task.title}' foi atribuída a você.\n\n"
                f"Prioridade: {task.priority}\nStatus: {task.status}")
        self.send_email(user.email, subject, body)
        self.notifications.append({
            'type': 'task_assigned',
            'user_id': user.id,
            'task_id': task.id,
            'timestamp': utc_now(),
        })

    def notify_task_overdue(self, user, task):
        subject = f"Task atrasada: {task.title}"
        body = f"Olá {user.name},\n\nA task '{task.title}' está atrasada!\n\nData limite: {task.due_date}"
        self.send_email(user.email, subject, body)

    def get_notifications(self, user_id):
        return [n for n in self.notifications if n['user_id'] == user_id]
