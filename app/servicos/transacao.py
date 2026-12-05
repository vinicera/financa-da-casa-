"""``Transacao``: gerenciador de contexto para alterar a casa com segurança.

Uso::

    with Transacao(casa, trava) as c:
        c.lancar_gasto(...)
        c.lancar_gasto(...)

- ``__enter__`` pega a trava (``Lock``): nenhuma outra thread mexe na casa
  enquanto o bloco roda.
- ``__exit__`` decide o fim da transação:
  * sem erro: confirma (as ações ficam valendo);
  * com erro: **desfaz** todas as ações feitas dentro do bloco (tudo ou
    nada) e deixa a exceção seguir para quem chamou;
  * em qualquer caso, devolve a trava (``finally``).
"""

import logging
import threading
from types import TracebackType

from ..modelos import Casa

log = logging.getLogger(__name__)


class Transacao:
    def __init__(self, casa: Casa, trava: threading.Lock) -> None:
        self._casa = casa
        self._trava = trava
        self._historico_no_inicio = 0
        self.confirmada = False

    def __enter__(self) -> Casa:
        self._trava.acquire()
        self._historico_no_inicio = self._casa.tamanho_historico
        return self._casa

    def __exit__(
        self,
        tipo: type[BaseException] | None,
        erro: BaseException | None,
        rastro: TracebackType | None,
    ) -> bool:
        try:
            if tipo is None:
                self.confirmada = True
            else:
                desfeitas = 0
                while self._casa.tamanho_historico > self._historico_no_inicio:
                    self._casa.desfazer()
                    desfeitas += 1
                log.info("Transação cancelada (%s: %s); %d ação(ões) desfeita(s).", tipo.__name__, erro, desfeitas)
        finally:
            self._trava.release()
        return False  # não engole a exceção: quem chamou decide o que fazer

    def __repr__(self) -> str:
        return f"Transacao(confirmada={self.confirmada})"
