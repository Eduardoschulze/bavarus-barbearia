"""Permissões de cada perfil (regra geral 9 do enunciado).

| Ação                                   | Cliente | Barbeiro      | Admin |
|----------------------------------------|---------|---------------|-------|
| Ver horários livres e agendar          | sim     | sim           | sim   |
| Ver a agenda                           | não     | só a própria  | todas |
| Mudar status / bloquear horários       | não     | só os próprios| todos |
| Bloquear a barbearia inteira           | não     | não           | sim   |
| Cadastrar / inativar barbeiros         | não     | não           | sim   |

O cliente não tem login: ele simplesmente não consegue chamar as rotas
/api/painel/* (recebe 401). As funções abaixo não dependem do banco e
são testadas em tests/test_permissoes.py.
"""

from services.erros import ErroNegocio

ADMIN = "ADMIN"
BARBEIRO = "BARBEIRO"


def eh_admin(usuario):
    return usuario["perfil"] == ADMIN


def exigir_admin(usuario):
    """RN17 - só o ADMIN cadastra e inativa barbeiros."""
    if not eh_admin(usuario):
        raise ErroNegocio("Apenas o administrador pode fazer isso.", 403)


def barbeiro_da_consulta(usuario, barbeiro_id_pedido):
    """RN16 - decide de qual barbeiro é a agenda consultada.

    Barbeiro: sempre a própria, mesmo que peça outra.
    Admin: a do barbeiro pedido, ou de todos (None) se não pedir nenhum.
    """
    if eh_admin(usuario):
        return barbeiro_id_pedido
    return usuario["id"]


def exigir_dono_do_registro(usuario, barbeiro_id_do_registro):
    """RN16 - barbeiro só altera agendamentos e bloqueios da própria agenda.

    Bloqueio da barbearia inteira (barbeiro_id None) só o admin altera.
    """
    if eh_admin(usuario):
        return
    if barbeiro_id_do_registro != usuario["id"]:
        raise ErroNegocio("Você só pode alterar a sua própria agenda.", 403)


def exigir_nao_e_o_proprio(usuario, barbeiro_id):
    """RN20 - o admin não pode inativar a si mesmo (a barbearia ficaria
    sem ninguém para cadastrar barbeiros)."""
    if usuario["id"] == barbeiro_id:
        raise ErroNegocio("Você não pode inativar o seu próprio usuário.", 422)
