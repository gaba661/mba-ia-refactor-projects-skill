"""Acesso a dados de usuários. Nenhuma função pública devolve a senha."""
from werkzeug.security import check_password_hash, generate_password_hash

from utils.constants import TIPO_CLIENTE


def listar(conn):
    rows = conn.execute("SELECT id, nome, email, tipo, criado_em FROM usuarios").fetchall()
    return [dict(r) for r in rows]


def buscar_por_id(conn, usuario_id):
    row = conn.execute(
        "SELECT id, nome, email, tipo, criado_em FROM usuarios WHERE id = ?", (usuario_id,)
    ).fetchone()
    return dict(row) if row else None


def autenticar(conn, email, senha):
    row = conn.execute(
        "SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ? ORDER BY id LIMIT 1", (email,)
    ).fetchone()
    if row is None or not row["senha"] or not check_password_hash(row["senha"], senha):
        return None
    return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}


def criar(conn, nome, email, senha, tipo=TIPO_CLIENTE):
    with conn:
        cursor = conn.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
            (nome, email, generate_password_hash(senha), tipo),
        )
    return cursor.lastrowid


def contar(conn):
    return conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
