"""Erros de domínio mapeados para status HTTP pelo error handler central."""


class AppError(Exception):
    status = 400

    def __init__(self, mensagem, status=None, extra=None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status = status or self.status
        self.extra = extra or {}


class ValidationError(AppError):
    status = 400


class NotFoundError(AppError):
    status = 404


class UnauthorizedError(AppError):
    status = 401


class ForbiddenError(AppError):
    status = 403
