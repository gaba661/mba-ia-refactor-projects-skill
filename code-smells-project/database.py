"""Conexão por requisição, transações, criação do schema e dados iniciais."""
import logging
import os
import secrets
import sqlite3
from contextlib import contextmanager
from urllib.parse import quote

from flask import current_app, g
from werkzeug.security import generate_password_hash

from utils.constants import TIPO_ADMIN, TIPO_CLIENTE

logger = logging.getLogger(__name__)

PREFIXOS_HASH = ("scrypt:", "pbkdf2:")

SCHEMA = """
CREATE TABLE IF NOT EXISTS produtos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    descricao TEXT,
    preco REAL,
    estoque INTEGER,
    categoria TEXT,
    ativo INTEGER DEFAULT 1,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT,
    email TEXT,
    senha TEXT,
    tipo TEXT DEFAULT 'cliente',
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER,
    status TEXT DEFAULT 'pendente',
    total REAL,
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS itens_pedido (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id INTEGER,
    produto_id INTEGER,
    quantidade INTEGER,
    preco_unitario REAL
);
"""

PRODUTOS_INICIAIS = [
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
]

# (nome, email, tipo) — as senhas vêm da configuração
USUARIOS_INICIAIS = [
    ("Admin", "admin@loja.com", TIPO_ADMIN),
    ("João Silva", "joao@email.com", TIPO_CLIENTE),
    ("Maria Santos", "maria@email.com", TIPO_CLIENTE),
]


def _conectar(caminho):
    conn = sqlite3.connect(caminho)
    conn.row_factory = sqlite3.Row
    return conn


def get_db():
    """Conexão da requisição atual (uma por contexto de aplicação)."""
    if "db" not in g:
        g.db = _conectar(current_app.config["DB_PATH"])
    return g.db


def close_db(exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def get_readonly_db():
    """Conexão somente leitura, usada pela consulta administrativa."""
    caminho = os.path.abspath(current_app.config["DB_PATH"])
    conn = sqlite3.connect("file:" + quote(caminho) + "?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def transaction(conn):
    """Executa um bloco de escritas de forma atômica (commit ou rollback)."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.rollback()
        raise
    else:
        conn.commit()


def limpar_dados(conn):
    with transaction(conn):
        conn.execute("DELETE FROM itens_pedido")
        conn.execute("DELETE FROM pedidos")
        conn.execute("DELETE FROM produtos")
        conn.execute("DELETE FROM usuarios")


def _senha_seed(valor, descricao):
    if valor:
        return valor
    gerada = secrets.token_urlsafe(12)
    logger.warning("%s não definida; senha gerada para os usuários de exemplo: %s", descricao, gerada)
    return gerada


def _seed(conn, config):
    if conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] != 0:
        return
    senha_admin = _senha_seed(config.get("SEED_ADMIN_PASSWORD"), "SEED_ADMIN_PASSWORD")
    senha_cliente = _senha_seed(config.get("SEED_CLIENT_PASSWORD"), "SEED_CLIENT_PASSWORD")
    with transaction(conn):
        conn.executemany(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            PRODUTOS_INICIAIS,
        )
        conn.executemany(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            [(nome, email, generate_password_hash(senha_admin if tipo == TIPO_ADMIN else senha_cliente), tipo)
             for nome, email, tipo in USUARIOS_INICIAIS],
        )


def _migrar_senhas_em_texto(conn):
    """Converte senhas antigas em texto puro para hash (bancos criados pela versão anterior)."""
    linhas = conn.execute("SELECT id, senha FROM usuarios").fetchall()
    pendentes = [(generate_password_hash(l["senha"]), l["id"]) for l in linhas
                 if l["senha"] and not l["senha"].startswith(PREFIXOS_HASH)]
    if pendentes:
        with transaction(conn):
            conn.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", pendentes)
        logger.info("%d senha(s) em texto puro convertida(s) para hash", len(pendentes))


def init_db(app):
    with app.app_context():
        conn = get_db()
        conn.executescript(SCHEMA)
        _seed(conn, app.config)
        _migrar_senhas_em_texto(conn)
