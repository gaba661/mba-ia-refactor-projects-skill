"""Acesso a dados da entidade produto."""

COLUNAS = "id, nome, descricao, preco, estoque, categoria, ativo, criado_em"


def _to_dict(linha):
    return dict(linha) if linha else None


def listar(conn):
    return [_to_dict(l) for l in conn.execute(f"SELECT {COLUNAS} FROM produtos").fetchall()]


def buscar_por_id(conn, produto_id):
    return _to_dict(conn.execute(f"SELECT {COLUNAS} FROM produtos WHERE id = ?", (produto_id,)).fetchone())


def buscar(conn, termo="", categoria=None, preco_min=None, preco_max=None):
    clausulas, params = [], []
    if termo:
        clausulas.append("(nome LIKE ? OR descricao LIKE ?)")
        padrao = f"%{termo}%"
        params += [padrao, padrao]
    if categoria:
        clausulas.append("categoria = ?")
        params.append(categoria)
    if preco_min:
        clausulas.append("preco >= ?")
        params.append(preco_min)
    if preco_max:
        clausulas.append("preco <= ?")
        params.append(preco_max)
    where = " AND ".join(["1=1"] + clausulas)
    return [_to_dict(l) for l in conn.execute(f"SELECT {COLUNAS} FROM produtos WHERE {where}", params).fetchall()]


def criar(conn, nome, descricao, preco, estoque, categoria):
    with conn:
        cursor = conn.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (nome, descricao, preco, estoque, categoria),
        )
    return cursor.lastrowid


def atualizar(conn, produto_id, nome, descricao, preco, estoque, categoria):
    with conn:
        conn.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (nome, descricao, preco, estoque, categoria, produto_id),
        )


def deletar(conn, produto_id):
    with conn:
        conn.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))


def baixar_estoque(conn, produto_id, quantidade):
    """Sem commit: deve rodar dentro da transação do chamador."""
    conn.execute("UPDATE produtos SET estoque = estoque - ? WHERE id = ?", (quantidade, produto_id))


def contar(conn):
    return conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
