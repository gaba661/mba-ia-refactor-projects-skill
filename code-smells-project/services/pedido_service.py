"""Fluxos de pedido que cruzam produtos e pedidos."""
from models import pedido as pedido_model
from models import produto as produto_model
from services import notificacao_service
from utils.constants import STATUS_PENDENTE
from utils.errors import ValidationError


def criar_pedido(conn, usuario_id, itens):
    """Valida estoque, grava pedido + itens e baixa o estoque numa única transação."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        total = 0
        precos = {}
        for item in itens:
            produto = produto_model.buscar_por_id(conn, item["produto_id"])
            if produto is None:
                raise ValidationError(f"Produto {item['produto_id']} não encontrado", com_sucesso=True)
            if produto["estoque"] < item["quantidade"]:
                raise ValidationError("Estoque insuficiente para " + produto["nome"], com_sucesso=True)
            precos[item["produto_id"]] = produto["preco"]
            total = total + produto["preco"] * item["quantidade"]

        pedido_id = pedido_model.inserir(conn, usuario_id, STATUS_PENDENTE, total)
        for item in itens:
            pedido_model.inserir_item(conn, pedido_id, item["produto_id"], item["quantidade"], precos[item["produto_id"]])
            produto_model.baixar_estoque(conn, item["produto_id"], item["quantidade"])
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    notificacao_service.pedido_criado(pedido_id, usuario_id)
    return {"pedido_id": pedido_id, "total": total}


def atualizar_status(conn, pedido_id, novo_status):
    pedido_model.atualizar_status(conn, pedido_id, novo_status)
    notificacao_service.status_alterado(pedido_id, novo_status)
