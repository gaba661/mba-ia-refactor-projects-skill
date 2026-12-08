"""Notificações de pedido (simuladas via log)."""
import logging

from utils.constants import STATUS_APROVADO, STATUS_CANCELADO

logger = logging.getLogger(__name__)


def pedido_criado(pedido_id, usuario_id):
    logger.info("Notificação (email/SMS/push): pedido %s criado para usuário %s", pedido_id, usuario_id)


def status_alterado(pedido_id, novo_status):
    if novo_status == STATUS_APROVADO:
        logger.info("Notificação: pedido %s aprovado, preparar envio", pedido_id)
    elif novo_status == STATUS_CANCELADO:
        logger.info("Notificação: pedido %s cancelado, devolver estoque", pedido_id)
