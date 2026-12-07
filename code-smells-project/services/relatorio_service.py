"""Relatório de vendas e regra de desconto por faixa de faturamento."""
from models import pedido as pedido_model
from utils.constants import FAIXAS_DESCONTO, STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE


def calcular_desconto(faturamento):
    for limite, percentual in FAIXAS_DESCONTO:
        if faturamento > limite:
            return faturamento * percentual
    return 0


def relatorio_vendas(conn):
    total_pedidos, faturamento, por_status = pedido_model.totais_vendas(
        conn, (STATUS_PENDENTE, STATUS_APROVADO, STATUS_CANCELADO)
    )
    if faturamento is None:
        faturamento = 0
    desconto = calcular_desconto(faturamento)
    return {
        "total_pedidos": total_pedidos,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": por_status[STATUS_PENDENTE],
        "pedidos_aprovados": por_status[STATUS_APROVADO],
        "pedidos_cancelados": por_status[STATUS_CANCELADO],
        "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
    }
