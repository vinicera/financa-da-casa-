"""Ponto de entrada: ``python main.py``.

Sobe o servidor web e abre o navegador. Na primeira execução (sem arquivo
de dados) grava os dados de exemplo para o sistema já ter o que mostrar.

Opções:
    --porta N         porta do servidor (padrão 8000)
    --exemplo         recria os dados de exemplo (apaga os dados atuais)
    --sem-navegador   não abre o navegador
"""

import argparse
import logging
import threading
import webbrowser

import uvicorn

from app.config import CAMINHO_DOS_DADOS, configurar_log
from app.exemplo import criar_casa_exemplo
from app.modelos import ErroDePersistencia
from app.repositorio import RepositorioJson

log = logging.getLogger("main")


def preparar_dados(recriar: bool) -> None:
    repositorio = RepositorioJson(CAMINHO_DOS_DADOS)
    if recriar or not repositorio.caminho.exists():
        try:
            repositorio.salvar(criar_casa_exemplo())
        except ErroDePersistencia as exc:
            log.error("Não foi possível gravar os dados de exemplo: %s", exc)
        else:
            log.info("Dados de exemplo gravados em %s", repositorio.caminho)


def main() -> None:
    parser = argparse.ArgumentParser(description="Finança da Casa — controle financeiro da casa.")
    parser.add_argument("--porta", type=int, default=8000)
    parser.add_argument("--exemplo", action="store_true", help="recria os dados de exemplo")
    parser.add_argument("--sem-navegador", action="store_true")
    args = parser.parse_args()

    configurar_log()
    preparar_dados(args.exemplo)
    endereco = f"http://127.0.0.1:{args.porta}"
    log.info("Abrindo %s (Ctrl+C para sair)", endereco)
    if not args.sem_navegador:
        threading.Timer(1.5, webbrowser.open, args=(endereco,)).start()
    uvicorn.run("app.main:app", host="127.0.0.1", port=args.porta, log_level="warning")


if __name__ == "__main__":
    main()
