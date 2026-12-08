"""Acesso a dados de pedidos e itens de pedido."""
from utils.constants import PRODUTO_DESCONHECIDO, STATUS_PENDENTE


def inserir(conn, usuario_id, total):
    """Sem commit: deve rodar dentro de uma transação do chamador."""
    cursor = conn.execute(
        "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
        (usuario_id, STATUS_PENDENTE, total),
    )
    return cursor.lastrowid


def inserir_item(conn, pedido_id, produto_id, quantidade, preco_unitario):
    """Sem commit: deve rodar dentro de uma transação do chamador."""
    conn.execute(
        "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
        (pedido_id, produto_id, quantidade, preco_unitario),
    )


def listar(conn, usuario_id=None):
    """Pedidos com seus itens em duas consultas (sem N+1)."""
    if usuario_id is None:
        pedidos = conn.execute(
            "SELECT id, usuario_id, status, total, criado_em FROM pedidos ORDER BY id"
        ).fetchall()
        itens = conn.execute(
            "SELECT i.pedido_id, i.produto_id, i.quantidade, i.preco_unitario, "
            "p.id AS produto_encontrado, p.nome AS produto_nome "
            "FROM itens_pedido i LEFT JOIN produtos p ON p.id = i.produto_id ORDER BY i.id"
        ).fetchall()
    else:
        pedidos = conn.execute(
            "SELECT id, usuario_id, status, total, criado_em FROM pedidos WHERE usuario_id = ? ORDER BY id",
            (usuario_id,),
        ).fetchall()
        itens = conn.execute(
            "SELECT i.pedido_id, i.produto_id, i.quantidade, i.preco_unitario, "
            "p.id AS produto_encontrado, p.nome AS produto_nome "
            "FROM itens_pedido i JOIN pedidos pe ON pe.id = i.pedido_id "
            "LEFT JOIN produtos p ON p.id = i.produto_id WHERE pe.usuario_id = ? ORDER BY i.id",
            (usuario_id,),
        ).fetchall()

    por_id = {}
    resultado = []
    for row in pedidos:
        pedido = dict(row)
        pedido["itens"] = []
        por_id[pedido["id"]] = pedido
        resultado.append(pedido)
    for item in itens:
        pedido = por_id.get(item["pedido_id"])
        if pedido is None:
            continue
        pedido["itens"].append({
            "produto_id": item["produto_id"],
            "produto_nome": item["produto_nome"] if item["produto_encontrado"] is not None else PRODUTO_DESCONHECIDO,
            "quantidade": item["quantidade"],
            "preco_unitario": item["preco_unitario"],
        })
    return resultado


def atualizar_status(conn, pedido_id, novo_status):
    with conn:
        conn.execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))


def resumo_vendas(conn):
    total_pedidos, faturamento = conn.execute("SELECT COUNT(*), SUM(total) FROM pedidos").fetchone()
    por_status = {row[0]: row[1] for row in
                  conn.execute("SELECT status, COUNT(*) FROM pedidos GROUP BY status").fetchall()}
    return {"total_pedidos": total_pedidos, "faturamento": faturamento, "por_status": por_status}


def contar(conn):
    return conn.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
