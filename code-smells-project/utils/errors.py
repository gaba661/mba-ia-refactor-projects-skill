"""Erros de domínio mapeados para respostas HTTP pelo error handler central."""


class AppError(Exception):
    status = 400

    def __init__(self, mensagem, status=None, com_sucesso=False):
        super().__init__(mensagem)
        self.mensagem = mensagem
        if status is not None:
            self.status = status
        # Algumas respostas originais incluem "sucesso": false junto do erro.
        self.com_sucesso = com_sucesso


class ValidationError(AppError):
    status = 400


class NotFoundError(AppError):
    status = 404


class UnauthorizedError(AppError):
    status = 401


class ForbiddenError(AppError):
    status = 403
