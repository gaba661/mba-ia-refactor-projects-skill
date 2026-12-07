"""Operações administrativas sobre o banco."""
from database import conectar


def resetar(conn):
    with conn:
        for tabela in ("itens_pedido", "pedidos", "produtos", "usuarios"):
            conn.execute(f"DELETE FROM {tabela}")


def consultar_somente_leitura(db_path, sql):
    """Executa uma única consulta numa conexão read-only (mode=ro)."""
    conn = conectar(db_path, somente_leitura=True)
    try:
        return [dict(l) for l in conn.execute(sql).fetchall()]
    finally:
        conn.close()
