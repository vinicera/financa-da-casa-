"""Serviços: transação (gerenciador de contexto) e gravação em segundo plano (thread)."""

from .gravador import GravadorEmSegundoPlano
from .transacao import Transacao

__all__ = ["GravadorEmSegundoPlano", "Transacao"]
