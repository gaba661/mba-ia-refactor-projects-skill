"""Acesso a dados de produtos."""


def _para_dict(row):
    return dict(row) if row else None


def listar(conn):
    rows = conn.execute(
        "SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em FROM produtos"
    ).fetchall()
    return [dict(r) for r in rows]


def buscar_por_id(conn, produto_id):
    row = conn.execute(
        "SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em FROM produtos WHERE id = ?",
        (produto_id,),
    ).fetchone()
    return _para_dict(row)


def buscar(conn, termo, categoria=None, preco_min=None, preco_max=None):
    condicoes, parametros = [], []
    if termo:
        condicoes.append("(nome LIKE ? OR descricao LIKE ?)")
        parametros += ["%" + termo + "%", "%" + termo + "%"]
    if categoria:
        condicoes.append("categoria = ?")
        parametros.append(categoria)
    if preco_min:
        condicoes.append("preco >= ?")
        parametros.append(preco_min)
    if preco_max:
        condicoes.append("preco <= ?")
        parametros.append(preco_max)
    sql = "SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em FROM produtos WHERE 1=1"
    for condicao in condicoes:  # fragmentos fixos; valores vão em `parametros`
        sql += " AND " + condicao
    return [dict(r) for r in conn.execute(sql, parametros).fetchall()]


def criar(conn, dados):
    with conn:
        cursor = conn.execute(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            (dados["nome"], dados["descricao"], dados["preco"], dados["estoque"], dados["categoria"]),
        )
    return cursor.lastrowid


def atualizar(conn, produto_id, dados):
    with conn:
        conn.execute(
            "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
            (dados["nome"], dados["descricao"], dados["preco"], dados["estoque"], dados["categoria"], produto_id),
        )


def deletar(conn, produto_id):
    with conn:
        conn.execute("DELETE FROM produtos WHERE id = ?", (produto_id,))


def baixar_estoque(conn, produto_id, quantidade):
    """Sem commit: deve rodar dentro de uma transação do chamador."""
    conn.execute("UPDATE produtos SET estoque = estoque - ? WHERE id = ?", (quantidade, produto_id))


def contar(conn):
    return conn.execute("SELECT COUNT(*) FROM produtos").fetchone()[0]
