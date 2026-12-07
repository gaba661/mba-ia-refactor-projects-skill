"""Configuração da aplicação lida de variáveis de ambiente."""
import os


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY')  # ausente → chave aleatória gerada em create_app()
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///tasks.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    DEBUG = os.environ.get('FLASK_DEBUG', '0') == '1'
    HOST = os.environ.get('HOST', '0.0.0.0')
    PORT = int(os.environ.get('PORT', '5000'))
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*')

    MAIL_HOST = os.environ.get('MAIL_HOST', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', '587'))
    MAIL_USER = os.environ.get('MAIL_USER', '')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
