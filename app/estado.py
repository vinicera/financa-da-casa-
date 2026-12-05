"""Estado compartilhado do servidor: a ``Casa`` carregada + repositório + gravador."""

import logging
import threading
from collections.abc import Callable
from datetime import date
from typing import TypeVar

from .ia import Classificador, ClassificadorKNN
from .modelos import Casa, CicloFinanceiro, ErroDePersistencia
from .repositorio import Repositorio
from .servicos import GravadorEmSegundoPlano, Transacao

T = TypeVar("T")
log = logging.getLogger(__name__)


class Estado:
    """Mantém a ``Casa`` em memória e manda gravar no repositório a cada alteração.

    O servidor atende requisições em várias threads ao mesmo tempo. Toda
    alteração passa por uma ``Transacao`` (que segura o ``Lock``) e a gravação
    no disco é feita pela thread do ``GravadorEmSegundoPlano``.
    """

    def __init__(
        self,
        repositorio: Repositorio,
        hoje: Callable[[], date] = date.today,
        classificador: Classificador | None = None,
    ) -> None:
        self._repositorio = repositorio
        self._trava = threading.Lock()
        self.hoje = hoje
        self.classificador = classificador or ClassificadorKNN(k=3)
        self.aviso_ao_iniciar: str | None = None
        try:
            casa = repositorio.carregar()
        except ErroDePersistencia as exc:
            # Recuperação: o arquivo ruim já foi copiado pelo repositório;
            # o sistema continua funcionando com uma casa vazia.
            log.error("%s Começando com uma casa vazia.", exc)
            self.aviso_ao_iniciar = str(exc)
            casa = Casa()
        self.casa: Casa = casa
        self.gravador = GravadorEmSegundoPlano(repositorio, lambda: self.casa, self._trava)

    def alterar(self, operacao: Callable[[Casa], T]) -> T:
        """Executa ``operacao(casa)`` numa transação e agenda a gravação.

        Se a operação lançar exceção, a transação desfaz o que ela fez e nada
        é gravado.
        """
        with Transacao(self.casa, self._trava) as casa:
            resultado = operacao(casa)
        self.gravador.agendar()
        return resultado

    def aguardar_gravacao(self) -> None:
        self.gravador.aguardar()

    def encerrar(self) -> None:
        """Chamado quando o servidor desliga: grava o que falta e para a thread."""
        self.gravador.encerrar()

    def ciclo(self, chave: str | None) -> CicloFinanceiro:
        """O ciclo pedido na URL (``?ciclo=2026-11-01``), ou o atual."""
        d = self.hoje()
        if chave:
            try:
                d = date.fromisoformat(chave)
            except ValueError:
                log.debug("Ciclo inválido na URL: %r", chave)
        return self.casa.ciclo_da_data(d)
