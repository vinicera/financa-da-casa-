from datetime import date

import pytest

from app.exemplo import criar_casa_exemplo
from app.ia import Classificador, ClassificadorKNN, ClassificadorNaiveBayes, Sugestao, avaliar, palavras

EXEMPLOS = [
    ("Feira de domingo", "mercado"),
    ("Compra do mês no supermercado", "mercado"),
    ("Padaria pão e leite", "mercado"),
    ("Pizza com os amigos", "lazer"),
    ("Cinema e pipoca", "lazer"),
    ("Conta de luz", "luz"),
]


def test_palavras_normaliza_texto():
    assert palavras("Farmácia (REMÉDIO) 2x") == {"farmacia", "remedio"}


def test_interface_nao_pode_ser_instanciada():
    with pytest.raises(TypeError):
        Classificador()  # type: ignore[abstract]


@pytest.mark.parametrize("classificador", [ClassificadorKNN(k=3), ClassificadorNaiveBayes()])
def test_estrategias_acertam_casos_claros(classificador: Classificador):
    classificador.treinar(EXEMPLOS)
    assert classificador.prever("Feira do sábado").rotulo == "mercado"
    assert classificador.prever("Pizza de sexta").rotulo == "lazer"


@pytest.mark.parametrize("classificador", [ClassificadorKNN(), ClassificadorNaiveBayes()])
def test_texto_desconhecido_nao_tem_sugestao(classificador: Classificador):
    classificador.treinar(EXEMPLOS)
    assert classificador.prever("Remédio") is None


def test_knn_rejeita_k_invalido():
    with pytest.raises(ValueError):
        ClassificadorKNN(k=0)


def test_sugestao_tem_str_legivel():
    assert str(Sugestao("mercado", 0.75)) == "mercado (75%)"


def test_avaliacao_compara_as_duas_estrategias():
    casa = criar_casa_exemplo(date(2026, 11, 16))
    exemplos = casa.exemplos_de_treino()
    assert len(exemplos) > 10
    assert avaliar(ClassificadorKNN(), exemplos) >= 0.8
    assert avaliar(ClassificadorNaiveBayes(), exemplos) >= 0.8
    assert avaliar(ClassificadorKNN(), exemplos[:1]) == 0.0


def test_casa_sugere_caixinha_pelo_historico():
    casa = criar_casa_exemplo(date(2026, 11, 16))
    sugestao = casa.sugerir_caixinha("Feira do sábado", ClassificadorKNN())
    assert casa.caixinha(sugestao.rotulo).nome == "Mercado"
    assert casa.sugerir_caixinha("Mensalidade da academia", ClassificadorKNN()) is None
