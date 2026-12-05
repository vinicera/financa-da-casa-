"""Onde a ``Casa`` é guardada (interface + duas implementações).

O resto do sistema só conhece a interface ``Repositorio`` (carregar/salvar).
Trocar o arquivo JSON por um banco de dados no futuro seria escrever outra
subclasse, sem mexer em nenhuma outra parte do código.

Erros de leitura e gravação viram ``ErroDePersistencia`` (exceção do
projeto), com a causa original encadeada por ``raise ... from``.
"""

import json
import logging
import os
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path

from .modelos import Casa, ErroDePersistencia, ErroFinanca

log = logging.getLogger(__name__)


class Repositorio(ABC):
    """Interface: só métodos abstratos."""

    @abstractmethod
    def carregar(self) -> Casa:
        """Lê a casa guardada (ou devolve uma casa vazia se ainda não há nada)."""

    @abstractmethod
    def salvar(self, casa: Casa) -> None:
        """Grava o estado atual da casa."""


class RepositorioEmMemoria(Repositorio):
    """Guarda só enquanto o programa roda — usado nos testes."""

    def __init__(self, casa: Casa | None = None) -> None:
        self._dados = (casa or Casa()).para_dict()

    def carregar(self) -> Casa:
        return Casa.de_dict(self._dados)

    def salvar(self, casa: Casa) -> None:
        self._dados = casa.para_dict()

    def __repr__(self) -> str:
        return "RepositorioEmMemoria()"


class RepositorioJson(Repositorio):
    """Guarda a casa inteira num arquivo ``.json``."""

    def __init__(self, caminho: str | Path) -> None:
        self.caminho = Path(caminho)

    def carregar(self) -> Casa:
        if not self.caminho.exists():
            log.info("Arquivo %s ainda não existe: começando com uma casa vazia.", self.caminho)
            return Casa()
        try:
            with self.caminho.open(encoding="utf-8") as f:
                dados = json.load(f)
            casa = Casa.de_dict(dados)
        except OSError as exc:
            raise ErroDePersistencia(f"Não foi possível ler {self.caminho}: {exc.strerror}.") from exc
        except (json.JSONDecodeError, KeyError, TypeError, ValueError, ErroFinanca) as exc:
            copia = self._guardar_copia_do_corrompido()
            raise ErroDePersistencia(
                f"O arquivo {self.caminho.name} está corrompido. Uma cópia foi guardada em {copia.name}."
            ) from exc
        else:
            log.info("Dados carregados de %s (%s).", self.caminho, casa)
            return casa

    def salvar(self, casa: Casa) -> None:
        # Escreve num arquivo temporário e troca no fim: se o programa cair no
        # meio da gravação, o arquivo antigo continua inteiro.
        temporario = self.caminho.with_suffix(".tmp")
        try:
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            with temporario.open("w", encoding="utf-8") as f:
                json.dump(casa.para_dict(), f, ensure_ascii=False, indent=2)
            os.replace(temporario, self.caminho)
        except OSError as exc:
            raise ErroDePersistencia(f"Não foi possível gravar {self.caminho}: {exc.strerror}.") from exc
        finally:
            # Se deu erro antes do os.replace, não deixa lixo para trás.
            temporario.unlink(missing_ok=True)

    def _guardar_copia_do_corrompido(self) -> Path:
        """Renomeia o arquivo ruim para não ser sobrescrito na próxima gravação."""
        copia = self.caminho.with_name(f"{self.caminho.stem}.corrompido-{datetime.now():%Y%m%d-%H%M%S}.json")
        os.replace(self.caminho, copia)
        log.warning("Arquivo corrompido movido para %s.", copia)
        return copia

    def __repr__(self) -> str:
        return f"RepositorioJson({str(self.caminho)!r})"
