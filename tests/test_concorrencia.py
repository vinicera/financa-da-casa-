"""Threads, transação (with) e persistência com tratamento de erro."""

import json
import threading
from datetime import date

import pytest

from app.estado import Estado
from app.modelos import Casa, Dinheiro, ErroDeNegocio, ErroDePersistencia, ErroFinanca, NaoEncontrado
from app.repositorio import RepositorioEmMemoria, RepositorioJson
from app.servicos import GravadorEmSegundoPlano, Transacao

R = Dinheiro.de_reais
HOJE = date(2026, 11, 16)


def test_muitas_threads_alterando_ao_mesmo_tempo(tmp_path):
    """Teste de concorrência determinístico: 30 threads lançam gastos juntas.

    A ``Barrier`` solta todas no mesmo instante. Sem o ``Lock`` da transação,
    duas threads poderiam inserir na lista ao mesmo tempo e um gasto sumiria.
    """
    repo = RepositorioJson(tmp_path / "casa.json")
    estado = Estado(repo, hoje=lambda: HOJE)
    n = 30
    largada = threading.Barrier(n)

    def lancar(i: int) -> None:
        largada.wait()
        estado.alterar(lambda casa: casa.lancar_gasto(f"Gasto {i}", R(i + 1), HOJE))

    threads = [threading.Thread(target=lancar, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    estado.aguardar_gravacao()

    ciclo = estado.casa.ciclo_da_data(HOJE)
    assert len(estado.casa.gastos_do_ciclo(ciclo)) == n
    assert estado.casa.tamanho_historico == n
    gravada = repo.carregar()  # o arquivo tem os 30 gastos
    assert len(gravada.gastos_do_ciclo(ciclo)) == n
    soma = sum((g.valor for g in gravada.gastos_do_ciclo(ciclo)), Dinheiro.zero())
    assert soma == R(sum(range(1, n + 1)))
    estado.encerrar()


def test_gravador_encerra_de_forma_limpa():
    repo = RepositorioEmMemoria()
    casa = Casa()
    with GravadorEmSegundoPlano(repo, lambda: casa, threading.Lock()) as gravador:
        casa.lancar_entrada("Salário", R(100), HOJE)
        gravador.agendar()
    assert not gravador._thread.is_alive()  # __exit__ fez join()
    assert gravador.gravacoes >= 1
    assert len(repo.carregar().entradas_do_ciclo(casa.ciclo_da_data(HOJE))) == 1
    with pytest.raises(RuntimeError):
        gravador.agendar()


def test_transacao_desfaz_tudo_se_der_erro():
    casa = Casa()
    trava = threading.Lock()
    with pytest.raises(NaoEncontrado):
        with Transacao(casa, trava) as c:
            c.lancar_gasto("Primeiro", R(10), HOJE)
            c.lancar_gasto("Segundo", R(20), HOJE)
            c.remover_gasto("nao-existe")  # falha no meio
    assert casa.gastos_do_ciclo(casa.ciclo_da_data(HOJE)) == []  # tudo ou nada
    assert not trava.locked()  # a trava foi devolvida (finally)


def test_transacao_confirma_sem_erro():
    casa = Casa()
    t = Transacao(casa, threading.Lock())
    with t as c:
        c.lancar_gasto("Pão", R(8), HOJE)
    assert t.confirmada
    assert len(casa.gastos_do_ciclo(casa.ciclo_da_data(HOJE))) == 1


def test_estado_nao_grava_alteracao_que_falhou():
    repo = RepositorioEmMemoria()
    estado = Estado(repo, hoje=lambda: HOJE)
    with pytest.raises(ErroDeNegocio):
        estado.alterar(lambda casa: casa.lancar_gasto("", R(5), HOJE))
    estado.aguardar_gravacao()
    assert estado.gravador.gravacoes == 0
    estado.encerrar()


def test_hierarquia_de_excecoes():
    assert issubclass(NaoEncontrado, ErroDeNegocio)
    assert issubclass(ErroDeNegocio, ErroFinanca)
    assert issubclass(ErroDePersistencia, ErroFinanca)
    assert not issubclass(ErroDePersistencia, ErroDeNegocio)


def test_json_corrompido_vira_erro_de_persistencia_e_guarda_copia(tmp_path):
    arquivo = tmp_path / "casa.json"
    arquivo.write_text("{ isto não é json", encoding="utf-8")
    with pytest.raises(ErroDePersistencia) as info:
        RepositorioJson(arquivo).carregar()
    assert isinstance(info.value.__cause__, json.JSONDecodeError)  # raise ... from
    assert not arquivo.exists()
    assert len(list(tmp_path.glob("casa.corrompido-*.json"))) == 1


def test_estado_se_recupera_de_arquivo_corrompido(tmp_path):
    arquivo = tmp_path / "casa.json"
    arquivo.write_text('{"caixinhas": [{"tipo": "inexistente"}]}', encoding="utf-8")
    estado = Estado(RepositorioJson(arquivo), hoje=lambda: HOJE)
    assert estado.aviso_ao_iniciar and "corrompido" in estado.aviso_ao_iniciar
    assert estado.casa.caixinhas == []  # seguiu funcionando com uma casa vazia
    estado.encerrar()


def test_erro_ao_gravar_vira_erro_de_persistencia(tmp_path):
    pasta = tmp_path / "pasta"
    pasta.mkdir()
    repo = RepositorioJson(pasta)  # o "arquivo" é uma pasta: gravar falha
    with pytest.raises(ErroDePersistencia):
        repo.salvar(Casa())
    assert not (tmp_path / "pasta.tmp").exists()  # finally limpou o temporário
