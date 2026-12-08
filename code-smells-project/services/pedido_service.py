"""Fluxos de pedido que cruzam produtos e pedidos."""
from database import transaction
from models import pedido_model, produto_model
from services import notificacao_service
from utils.errors import AppError


def _erro_pedido(mensagem):
    return AppError(mensagem, status=400, extra={"sucesso": False})


def criar_pedido(conn, usuario_id, itens):
    """Valida estoque e grava pedido, itens e baixa de estoque numa única transação."""
    with transaction(conn):
        produtos = {}
        quantidade_por_produto = {}
        total = 0
        for item in itens:
            produto_id = item["produto_id"]
            produto = produtos.get(produto_id) or produto_model.buscar_por_id(conn, produto_id)
            if produto is None:
                raise _erro_pedido("Produto " + str(produto_id) + " não encontrado")
            produtos[produto_id] = produto
            quantidade_por_produto[produto_id] = quantidade_por_produto.get(produto_id, 0) + item["quantidade"]
            if produto["estoque"] < quantidade_por_produto[produto_id]:
                raise _erro_pedido("Estoque insuficiente para " + produto["nome"])
            total = total + (produto["preco"] * item["quantidade"])

        pedido_id = pedido_model.inserir(conn, usuario_id, total)
        for item in itens:
            produto = produtos[item["produto_id"]]
            pedido_model.inserir_item(conn, pedido_id, item["produto_id"], item["quantidade"], produto["preco"])
            produto_model.baixar_estoque(conn, item["produto_id"], item["quantidade"])

    notificacao_service.pedido_criado(pedido_id, usuario_id)
    return {"pedido_id": pedido_id, "total": total}


def atualizar_status(conn, pedido_id, novo_status):
    pedido_model.atualizar_status(conn, pedido_id, novo_status)
    notificacao_service.status_alterado(pedido_id, novo_status)
