"""Componente de IA: sugere a caixinha de um gasto pela descrição.

O sistema aprende com os gastos já lançados. Se a casa sempre lança "Feira"
e "Compra do mês" na caixinha Mercado, um gasto novo "Feira do sábado" deve
cair em Mercado também.

Duas estratégias implementam a mesma interface ``Classificador``:

- ``ClassificadorKNN``: k vizinhos mais próximos. Compara a descrição nova
  com cada exemplo (similaridade de Jaccard entre palavras) e faz uma
  votação ponderada entre os ``k`` mais parecidos.
- ``ClassificadorNaiveBayes``: probabilidade. Conta quantas vezes cada
  palavra aparece em cada caixinha e escolhe a caixinha mais provável
  (Naive Bayes multinomial com suavização de Laplace).

As duas são comparadas por ``avaliar()`` (validação "deixa um de fora").
"""

import math
import unicodedata
from abc import ABC, abstractmethod
from collections import Counter, defaultdict
from dataclasses import dataclass

PALAVRAS_IGNORADAS = frozenset({"com", "das", "dos", "para", "por", "uma", "que", "mes", "the"})


def palavras(texto: str) -> set[str]:
    """Normaliza o texto: minúsculas, sem acento, sem números, palavras com 3+ letras.

    ``"Farmácia (remédio) 2x"`` -> ``{"farmacia", "remedio"}``.
    """
    sem_acento = unicodedata.normalize("NFKD", texto.casefold())
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    limpo = "".join(c if c.isalpha() else " " for c in sem_acento)
    return {p for p in limpo.split() if len(p) >= 3 and p not in PALAVRAS_IGNORADAS}


@dataclass(frozen=True)
class Sugestao:
    """Resposta de um classificador: o rótulo previsto e a confiança (0 a 1)."""

    rotulo: str
    confianca: float

    def __str__(self) -> str:
        return f"{self.rotulo} ({self.confianca:.0%})"


class Classificador(ABC):
    """Interface: só métodos abstratos. Toda estratégia de IA a implementa."""

    @abstractmethod
    def treinar(self, exemplos: list[tuple[str, str]]) -> None:
        """Aprende com pares ``(descrição, rótulo)``."""

    @abstractmethod
    def prever(self, texto: str) -> Sugestao | None:
        """Rótulo mais provável para ``texto``, ou ``None`` se não souber."""


class ClassificadorKNN(Classificador):
    """k vizinhos mais próximos com similaridade de Jaccard."""

    def __init__(self, k: int = 3) -> None:
        if k < 1:
            raise ValueError("k precisa ser pelo menos 1.")
        self._k = k
        self._exemplos: list[tuple[set[str], str]] = []

    @staticmethod
    def similaridade(a: set[str], b: set[str]) -> float:
        """Jaccard: palavras em comum ÷ palavras no total (0 = nada a ver, 1 = iguais)."""
        if not a or not b:
            return 0.0
        return len(a & b) / len(a | b)

    def treinar(self, exemplos: list[tuple[str, str]]) -> None:
        self._exemplos = [(palavras(texto), rotulo) for texto, rotulo in exemplos]

    def prever(self, texto: str) -> Sugestao | None:
        alvo = palavras(texto)
        vizinhos = sorted(
            ((self.similaridade(alvo, p), rotulo) for p, rotulo in self._exemplos),
            key=lambda par: par[0],
            reverse=True,
        )[: self._k]
        votos: dict[str, float] = defaultdict(float)
        for sim, rotulo in vizinhos:
            if sim > 0:
                votos[rotulo] += sim  # voto ponderado: vizinho mais parecido pesa mais
        if not votos:
            return None
        rotulo, peso = max(votos.items(), key=lambda par: par[1])
        return Sugestao(rotulo, peso / sum(votos.values()))

    def __repr__(self) -> str:
        return f"ClassificadorKNN(k={self._k}, exemplos={len(self._exemplos)})"


class ClassificadorNaiveBayes(Classificador):
    """Naive Bayes multinomial com suavização de Laplace."""

    def __init__(self) -> None:
        self._limpar()

    def _limpar(self) -> None:
        self._docs_por_rotulo: Counter[str] = Counter()
        self._palavras_por_rotulo: dict[str, Counter[str]] = defaultdict(Counter)
        self._vocabulario: set[str] = set()

    def treinar(self, exemplos: list[tuple[str, str]]) -> None:
        self._limpar()  # recomeça do zero
        for texto, rotulo in exemplos:
            ps = palavras(texto)
            self._docs_por_rotulo[rotulo] += 1
            self._palavras_por_rotulo[rotulo].update(ps)
            self._vocabulario |= ps

    def prever(self, texto: str) -> Sugestao | None:
        ps = palavras(texto) & self._vocabulario  # palavra nunca vista não ajuda a decidir
        if not ps:
            return None
        total_docs = sum(self._docs_por_rotulo.values())
        v = len(self._vocabulario)
        log_probs: dict[str, float] = {}
        for rotulo, n_docs in self._docs_por_rotulo.items():
            contagem = self._palavras_por_rotulo[rotulo]
            total = sum(contagem.values())
            lp = math.log(n_docs / total_docs)
            for p in ps:
                lp += math.log((contagem[p] + 1) / (total + v))  # Laplace: nunca dá log(0)
            log_probs[rotulo] = lp
        # Converte log-probabilidades em probabilidades que somam 1 (softmax estável).
        maior = max(log_probs.values())
        exp = {r: math.exp(lp - maior) for r, lp in log_probs.items()}
        rotulo = max(exp, key=exp.__getitem__)
        return Sugestao(rotulo, exp[rotulo] / sum(exp.values()))

    def __repr__(self) -> str:
        return f"ClassificadorNaiveBayes(rotulos={len(self._docs_por_rotulo)}, vocabulario={len(self._vocabulario)})"


def avaliar(classificador: Classificador, exemplos: list[tuple[str, str]]) -> float:
    """Acurácia "deixa um de fora": treina sem o exemplo i e tenta acertar o i.

    Devolve a fração de acertos (0 a 1). Com menos de 2 exemplos devolve 0.
    """
    if len(exemplos) < 2:
        return 0.0
    acertos = 0
    for i, (texto, rotulo) in enumerate(exemplos):
        classificador.treinar(exemplos[:i] + exemplos[i + 1 :])
        sugestao = classificador.prever(texto)
        acertos += sugestao is not None and sugestao.rotulo == rotulo
    return acertos / len(exemplos)
