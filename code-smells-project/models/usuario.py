"""Acesso a dados da entidade usuário. Nunca devolve a coluna senha."""
from werkzeug.security import check_password_hash, generate_password_hash

from utils.constants import TIPO_USUARIO_PADRAO

COLUNAS_PUBLICAS = "id, nome, email, tipo, criado_em"


def _to_dict(linha):
    return dict(linha) if linha else None


def listar(conn):
    return [_to_dict(l) for l in conn.execute(f"SELECT {COLUNAS_PUBLICAS} FROM usuarios").fetchall()]


def buscar_por_id(conn, usuario_id):
    return _to_dict(conn.execute(f"SELECT {COLUNAS_PUBLICAS} FROM usuarios WHERE id = ?", (usuario_id,)).fetchone())


def autenticar(conn, email, senha):
    linhas = conn.execute("SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ?", (email,)).fetchall()
    for linha in linhas:
        if linha["senha"] and check_password_hash(linha["senha"], senha):
            return {"id": linha["id"], "nome": linha["nome"], "email": linha["email"], "tipo": linha["tipo"]}
    return None


def criar(conn, nome, email, senha, tipo=TIPO_USUARIO_PADRAO):
    with conn:
        cursor = conn.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), tipo),
        )
    return cursor.lastrowid


def contar(conn):
    return conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
