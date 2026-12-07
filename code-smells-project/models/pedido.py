"""Acesso a dados de pedidos e itens de pedido."""

_SELECT_COM_ITENS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
"""


def _agrupar(linhas):
    pedidos = {}
    for linha in linhas:
        pedido = pedidos.get(linha["id"])
        if pedido is None:
            pedido = pedidos[linha["id"]] = {
                "id": linha["id"],
                "usuario_id": linha["usuario_id"],
                "status": linha["status"],
                "total": linha["total"],
                "criado_em": linha["criado_em"],
                "itens": [],
            }
        if linha["item_id"] is not None:
            pedido["itens"].append({
                "produto_id": linha["produto_id"],
                "produto_nome": linha["produto_nome"] if linha["produto_nome"] is not None else "Desconhecido",
                "quantidade": linha["quantidade"],
                "preco_unitario": linha["preco_unitario"],
            })
    return list(pedidos.values())


def listar(conn):
    return _agrupar(conn.execute(_SELECT_COM_ITENS + " ORDER BY p.id, i.id").fetchall())


def listar_por_usuario(conn, usuario_id):
    return _agrupar(
        conn.execute(_SELECT_COM_ITENS + " WHERE p.usuario_id = ? ORDER BY p.id, i.id", (usuario_id,)).fetchall()
    )


def inserir(conn, usuario_id, status, total):
    """Sem commit: deve rodar dentro da transação do chamador."""
    return conn.execute(
        "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)", (usuario_id, status, total)
    ).lastrowid


def inserir_item(conn, pedido_id, produto_id, quantidade, preco_unitario):
    """Sem commit: deve rodar dentro da transação do chamador."""
    conn.execute(
        "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
        (pedido_id, produto_id, quantidade, preco_unitario),
    )


def atualizar_status(conn, pedido_id, novo_status):
    with conn:
        conn.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))


def contar(conn):
    return conn.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]


def totais_vendas(conn, status_contados):
    """Retorna (total de pedidos, soma dos totais, {status: quantidade})."""
    total_pedidos, faturamento = conn.execute("SELECT COUNT(*), SUM(total) FROM pedidos").fetchone()
    marcadores = ", ".join("?" for _ in status_contados)
    por_status = dict.fromkeys(status_contados, 0)
    for linha in conn.execute(
        f"SELECT status, COUNT(*) AS n FROM pedidos WHERE status IN ({marcadores}) GROUP BY status",
        list(status_contados),
    ):
        por_status[linha["status"]] = linha["n"]
    return total_pedidos, faturamento, por_status
