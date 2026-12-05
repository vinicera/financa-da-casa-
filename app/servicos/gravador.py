"""Gravação em segundo plano: uma thread dedicada salva a casa no disco.

Problema: gravar o JSON a cada clique deixa a resposta da página esperando
o disco. Solução (produtor–consumidor):

- As requisições (produtoras) só colocam um **pedido** numa ``Queue`` e
  respondem na hora.
- Uma única thread **consumidora** tira os pedidos da fila e grava. Se
  chegaram vários pedidos enquanto ela gravava, uma gravação só atende
  todos (o arquivo guarda sempre o estado mais recente).

Sincronização:

- ``Queue`` já é segura entre threads (tem trava interna).
- A gravação lê a casa segurando o **mesmo** ``Lock`` usado pelas
  alterações: o arquivo nunca recebe uma casa "pela metade".

Encerramento limpo: ``encerrar()`` coloca um sinal de parada na fila e faz
``join()`` — a thread termina depois de gravar o que estava pendente. A
thread é ``daemon`` só como rede de segurança: se alguém esquecer de chamar
``encerrar()``, ela não impede o Python de sair.
"""

import logging
import queue
import threading
from collections.abc import Callable
from types import TracebackType

from ..modelos import Casa, ErroFinanca
from ..repositorio import Repositorio

log = logging.getLogger(__name__)

_PARAR = object()  # sinal de parada colocado na fila


class GravadorEmSegundoPlano:
    def __init__(self, repositorio: Repositorio, casa: Callable[[], Casa], trava: threading.Lock) -> None:
        self._repositorio = repositorio
        self._casa = casa
        self._trava = trava
        self._fila: queue.Queue[object] = queue.Queue()
        self._thread = threading.Thread(target=self._trabalhar, name="gravador", daemon=True)
        self.gravacoes = 0
        self.ultimo_erro: ErroFinanca | None = None
        self._thread.start()

    # -- lado produtor (chamado pelas requisições) -----------------------------

    def agendar(self) -> None:
        """Pede uma gravação. Não espera o disco."""
        if not self._thread.is_alive():
            raise RuntimeError("O gravador já foi encerrado.")
        self._fila.put(True)

    def aguardar(self) -> None:
        """Bloqueia até todos os pedidos já feitos estarem gravados."""
        self._fila.join()

    def encerrar(self) -> None:
        """Grava o que falta e termina a thread (encerramento limpo)."""
        if self._thread.is_alive():
            self._fila.put(_PARAR)
            self._thread.join()
            log.info("Gravador encerrado após %d gravação(ões).", self.gravacoes)

    # -- lado consumidor (roda na thread "gravador") ---------------------------

    def _trabalhar(self) -> None:
        while True:
            pedido = self._fila.get()
            pedidos = [pedido]
            while True:  # junta os pedidos que chegaram enquanto esperava
                try:
                    pedidos.append(self._fila.get_nowait())
                except queue.Empty:
                    break
            try:
                if any(p is not _PARAR for p in pedidos):
                    self._gravar()
            finally:
                for _ in pedidos:
                    self._fila.task_done()
            if any(p is _PARAR for p in pedidos):
                return

    def _gravar(self) -> None:
        try:
            with self._trava:
                self._repositorio.salvar(self._casa())
        except ErroFinanca as exc:
            # Não derruba a thread: registra e tenta de novo no próximo pedido.
            self.ultimo_erro = exc
            log.error("Falha ao gravar: %s", exc)
        else:
            self.gravacoes += 1
            self.ultimo_erro = None
            log.debug("Casa gravada (%d).", self.gravacoes)

    # -- também pode ser usado com "with" --------------------------------------

    def __enter__(self) -> "GravadorEmSegundoPlano":
        return self

    def __exit__(
        self,
        tipo: type[BaseException] | None,
        erro: BaseException | None,
        rastro: TracebackType | None,
    ) -> bool:
        self.encerrar()
        return False

    def __repr__(self) -> str:
        return f"GravadorEmSegundoPlano(ativo={self._thread.is_alive()}, gravacoes={self.gravacoes})"
