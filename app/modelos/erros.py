"""Exceções do sistema (hierarquia própria de classes de erro).

    ErroFinanca (raiz do projeto)
    ├── ErroDeNegocio          — uma regra do sistema foi violada
    │   └── NaoEncontrado      — o item pedido não existe
    └── ErroDePersistencia     — falha ao ler ou gravar os dados em arquivo

Quem quer tratar "qualquer erro do sistema" captura ``ErroFinanca``; quem
quer tratar só um caso específico captura a subclasse.
"""


class ErroFinanca(Exception):
    """Raiz de todos os erros do projeto Finança da Casa."""


class ErroDeNegocio(ErroFinanca):
    """Uma regra do sistema foi violada (ex.: valor negativo)."""


class NaoEncontrado(ErroDeNegocio):
    """O item pedido não existe."""


class ErroDePersistencia(ErroFinanca):
    """Não foi possível ler ou gravar os dados (arquivo corrompido, disco cheio…)."""
