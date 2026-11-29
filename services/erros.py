"""Exceção usada para devolver mensagens claras ao usuário."""


class ErroNegocio(Exception):
    """Erro esperado: dado inválido ou regra de negócio violada.

    `status` é o código HTTP devolvido pela API:
      400 = dado inválido, 404 = não encontrado,
      409 = conflito (ex.: horário já ocupado), 422 = regra de negócio.
    """

    def __init__(self, mensagem, status=400):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status = status
