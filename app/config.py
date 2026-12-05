"""Configurações lidas do ambiente."""

import logging
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CAMINHO_DOS_DADOS = Path(os.environ.get("FINANCA_DADOS", RAIZ / "dados" / "casa.json"))
NIVEL_DO_LOG = os.environ.get("FINANCA_LOG", "INFO").upper()
"""``DEBUG``, ``INFO``, ``WARNING`` ou ``ERROR`` (variável de ambiente ``FINANCA_LOG``)."""


def configurar_log(nivel: str = NIVEL_DO_LOG) -> None:
    """Log no terminal com hora, nível, thread e módulo."""
    logging.basicConfig(
        level=getattr(logging, nivel, logging.INFO),
        format="%(asctime)s %(levelname)-7s [%(threadName)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )
