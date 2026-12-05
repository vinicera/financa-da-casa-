"""Gera o relatório técnico em PDF (docs/relatorio-tecnico.pdf).

Uso (na raiz do projeto, depois de gerar a UML):

    pip install -r requirements-docs.txt
    python docs/ferramentas/gerar_uml.py
    python docs/ferramentas/gerar_relatorio.py

O relatório busca sozinho as informações que mudam com o código:
- arquivo e linha de cada conceito (Anexo B), procurando no código-fonte;
- resultado dos testes (roda o pytest);
- acurácia das duas estratégias de IA nos dados de exemplo;
- um log real de execução com várias threads.
"""

import io
import logging
import re
import subprocess
import sys
import tempfile
import threading
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(RAIZ))

import gerar_uml  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY  # noqa: E402
from reportlab.lib.pagesizes import A4, landscape  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import (  # noqa: E402
    BaseDocTemplate,
    Frame,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from uml import FONTE, FONTE_B, FONTE_I  # noqa: E402  (registra as fontes)

SAIDA = RAIZ / "docs" / "relatorio-tecnico.pdf"
EQUIPE = ["Vinícius Borelli", "Arthur Lopes", "Mauricio Nimer"]
REPOSITORIO = "github.com/vinicera/financa-da-casa-"

AZUL = colors.HexColor("#0b69a3")
CINZA = colors.HexColor("#616e7c")
FUNDO = colors.HexColor("#f0f4f8")

# ============================================================================
# Estilos
# ============================================================================

E = {
    "corpo": ParagraphStyle("corpo", fontName=FONTE, fontSize=10, leading=14.2, alignment=TA_JUSTIFY, spaceAfter=6),
    "h1": ParagraphStyle("h1", fontName=FONTE_B, fontSize=15, leading=19, textColor=AZUL, spaceBefore=10, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName=FONTE_B, fontSize=11.5, leading=15, spaceBefore=8, spaceAfter=4),
    "celula": ParagraphStyle("celula", fontName=FONTE, fontSize=8.4, leading=10.6),
    "celula_b": ParagraphStyle("celula_b", fontName=FONTE_B, fontSize=8.4, leading=10.6),
    "legenda": ParagraphStyle("legenda", fontName=FONTE_I, fontSize=8.5, leading=11, textColor=CINZA, alignment=TA_CENTER, spaceAfter=8),
    "codigo": ParagraphStyle("codigo", fontName="Courier", fontSize=7.4, leading=9.2, backColor=FUNDO, borderPadding=6, spaceAfter=10),
    "lista": ParagraphStyle("lista", fontName=FONTE, fontSize=10, leading=14, leftIndent=14, bulletIndent=4, spaceAfter=2),
    "capa_t": ParagraphStyle("capa_t", fontName=FONTE_B, fontSize=30, leading=36, textColor=AZUL, alignment=TA_CENTER),
    "capa_s": ParagraphStyle("capa_s", fontName=FONTE, fontSize=12, leading=17, alignment=TA_CENTER, textColor=CINZA),
    "capa_c": ParagraphStyle("capa_c", fontName=FONTE, fontSize=11, leading=16, alignment=TA_CENTER),
}


def P(texto: str, estilo: str = "corpo") -> Paragraph:
    return Paragraph(texto, E[estilo])


def itens(*textos: str) -> list[Paragraph]:
    return [Paragraph(t, E["lista"], bulletText="•") for t in textos]


def tabela(linhas: list[list], larguras: list[float], cabecalho: bool = True) -> Table:
    dados = [
        [c if not isinstance(c, str) else P(c, "celula_b" if (cabecalho and i == 0) else "celula") for c in linha]
        for i, linha in enumerate(linhas)
    ]
    t = Table(dados, colWidths=larguras, repeatRows=1 if cabecalho else 0)
    estilo = [
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bcccdc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if cabecalho:
        estilo.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9eaf7")))
    t.setStyle(TableStyle(estilo))
    return t


# ============================================================================
# Informações tiradas do próprio código
# ============================================================================


def onde(arquivo: str, padrao: str) -> str:
    """``"app/x.py:42"`` — linha da primeira ocorrência de ``padrao`` (regex)."""
    linhas = (RAIZ / arquivo).read_text(encoding="utf-8").splitlines()
    for n, linha in enumerate(linhas, 1):
        if re.search(padrao, linha):
            return f"<font name='Courier' size='7.6'>{arquivo}:{n}</font>"
    raise ValueError(f"Não achei {padrao!r} em {arquivo}")


def rodar_testes() -> tuple[dict[str, int], int, int, str]:
    """Roda o pytest e devolve (testes por arquivo, total, falhas, versão do Python)."""
    python = RAIZ / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    python = python if python.exists() else Path(sys.executable)
    with tempfile.TemporaryDirectory() as pasta:
        xml = Path(pasta) / "junit.xml"
        subprocess.run([str(python), "-m", "pytest", "-q", f"--junitxml={xml}"], cwd=RAIZ, capture_output=True, check=False)
        raiz = ET.parse(xml).getroot()
    por_arquivo: Counter[str] = Counter()
    falhas = 0
    for caso in raiz.iter("testcase"):
        modulo = caso.get("classname", "").split(".")[1] if "." in caso.get("classname", "") else caso.get("classname", "")
        por_arquivo[f"{modulo}.py"] += 1
        falhas += any(f.tag in ("failure", "error") for f in caso)
    versao = subprocess.run([str(python), "--version"], capture_output=True, text=True).stdout.strip()
    return dict(sorted(por_arquivo.items())), sum(por_arquivo.values()), falhas, versao


def avaliar_ia() -> tuple[int, float, float, list[tuple[str, str, str]]]:
    from app.exemplo import criar_casa_exemplo
    from app.ia import ClassificadorKNN, ClassificadorNaiveBayes, avaliar

    casa = criar_casa_exemplo(date(2026, 12, 4))
    exemplos = casa.exemplos_de_treino()
    knn = avaliar(ClassificadorKNN(k=3), exemplos)
    nb = avaliar(ClassificadorNaiveBayes(), exemplos)
    amostras = []
    for texto in ["Feira do sábado", "Carne para churrasco", "Pizza de aniversário", "Conta de luz de dezembro", "Mensalidade da academia"]:
        linha = [texto]
        for c in (ClassificadorKNN(k=3), ClassificadorNaiveBayes()):
            s = casa.sugerir_caixinha(texto, c)
            linha.append(f"{casa.caixinha(s.rotulo).nome} ({s.confianca:.0%})" if s else "sem sugestão")
        amostras.append(tuple(linha))
    return len(exemplos), knn, nb, amostras


def log_de_threads() -> str:
    """Executa 4 threads lançando gastos ao mesmo tempo e devolve o log gerado."""
    from app.estado import Estado
    from app.modelos import Dinheiro
    from app.repositorio import RepositorioJson

    saida = io.StringIO()
    handler = logging.StreamHandler(saida)
    handler.setFormatter(logging.Formatter("%(relativeCreated)6.0fms %(levelname)-5s [%(threadName)-9s] %(message)s"))
    raiz = logging.getLogger("app")
    raiz.setLevel(logging.DEBUG)
    raiz.addHandler(handler)
    demo = logging.getLogger("app.demo")
    try:
        with tempfile.TemporaryDirectory() as pasta:
            estado = Estado(RepositorioJson(Path(pasta) / "casa.json"), hoje=lambda: date(2026, 12, 4))
            largada = threading.Barrier(4)

            def morador(nome: str, gasto: str, valor: float) -> None:
                largada.wait()
                estado.alterar(lambda casa: casa.lancar_gasto(gasto, Dinheiro.de_reais(valor), date(2026, 12, 4)))
                demo.info("%s lançou “%s”", nome, gasto)

            threads = [
                threading.Thread(target=morador, args=a, name=a[0])
                for a in [("ana", "Padaria", 12.5), ("bruno", "Farmácia", 40), ("carla", "Feira", 55.9), ("davi", "Uber", 23)]
            ]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            estado.aguardar_gravacao()
            demo.info("Gastos na casa: %d · histórico: %d", len(estado.casa.gastos_do_ciclo(estado.casa.ciclo_da_data(date(2026, 12, 4)))), estado.casa.tamanho_historico)
            estado.encerrar()
    finally:
        raiz.removeHandler(handler)
    texto = saida.getvalue()
    return re.sub(r"[A-Z]:\\[^ ]*?\\casa\.json", "casa.json", texto).replace(tempfile.gettempdir(), "<tmp>")


# ============================================================================
# Conteúdo
# ============================================================================


def capa() -> list:
    return [
        Spacer(1, 2.2 * cm),
        P("UNIVERSIDADE FEDERAL DE CATALÃO · INSTITUTO DE MATEMÁTICA E TECNOLOGIA", "capa_s"),
        P("Bacharelado em Inteligência Artificial · Programação Orientada a Objetos (Python)", "capa_s"),
        Spacer(1, 3 * cm),
        P("Finança da Casa", "capa_t"),
        Spacer(1, 0.4 * cm),
        P("Controle financeiro para casas compartilhadas, com sugestão de categoria por IA", "capa_s"),
        Spacer(1, 0.4 * cm),
        P("<b>Relatório técnico — Trabalho Final em Grupo</b>", "capa_c"),
        Spacer(1, 3 * cm),
        P("<b>Equipe</b>", "capa_c"),
        *[P(nome, "capa_c") for nome in EQUIPE],
        Spacer(1, 1 * cm),
        P("<b>Docente:</b> Prof. Dr. Márcio de Souza Dias", "capa_c"),
        P(f"<b>Repositório:</b> {REPOSITORIO}", "capa_c"),
        Spacer(1, 2.5 * cm),
        P("Catalão, 4 de dezembro de 2026", "capa_c"),
        PageBreak(),
    ]


def introducao() -> list:
    return [
        P("1. Introdução e contexto", "h1"),
        P(
            "Quem divide a casa com outras pessoas precisa responder todo mês às mesmas perguntas: quanto entrou, "
            "quanto já tem destino (aluguel, mercado, reserva), quanto ainda está livre e se os gastos estão no ritmo "
            "certo para o mês. O <b>Finança da Casa</b> organiza essas respostas. O dinheiro do ciclo é dividido em "
            "<b>caixinhas</b> (contas fixas, gastos variáveis, reservas e objetivos com meta); os moradores lançam "
            "<b>gastos</b>, <b>entradas</b> e <b>compras parceladas</b>, e o sistema calcula o resumo do ciclo, os "
            "próximos vencimentos e o ritmo de gasto. Qualquer operação pode ser desfeita."
        ),
        P(
            "O tema foi proposto como <b>tema livre (finanças)</b>. O componente de inteligência artificial é um "
            "<b>classificador de gastos</b>: a partir da descrição digitada (\"Feira do sábado\"), o sistema sugere "
            "em qual caixinha o gasto deve entrar, aprendendo com o histórico da própria casa."
        ),
        P("1.1 Tecnologias e execução", "h2"),
        P(
            "Python 3.11+ e biblioteca padrão para todo o domínio (classes, IA, threads, persistência). Como apoio: "
            "FastAPI e Jinja2 para a interface web e a API, uvicorn como servidor e pytest para os testes. "
            "Os dados ficam em <font name='Courier'>dados/casa.json</font>."
        ),
        Preformatted(
            "pip install -r requirements.txt\n"
            "python main.py                 # sobe o servidor e abre http://127.0.0.1:8000\n"
            "python main.py --exemplo       # recria os dados de exemplo (seed)\n"
            "pip install -r requirements-dev.txt && pytest   # testes",
            E["codigo"],
        ),
        P(
            "Na primeira execução, <font name='Courier'>main.py</font> grava dados de exemplo (sete caixinhas, "
            "três entradas, dois parcelamentos e gastos de três ciclos), então o sistema já pode ser demonstrado "
            "sem configuração. A interface é web (item (d) do menu de funcionalidades adicionais) e a regra de "
            "negócio não depende dela: toda a lógica está nas classes de <font name='Courier'>app/modelos</font>, "
            "<font name='Courier'>app/ia</font> e <font name='Courier'>app/servicos</font>."
        ),
        P("1.2 Organização do código", "h2"),
        tabela(
            [
                ["Pasta / arquivo", "Responsabilidade"],
                ["app/modelos/", "Domínio: Casa, Caixinha e subclasses, Lancamento, Parcelamento, Dinheiro, CicloFinanceiro, ações (Command), exceções"],
                ["app/estruturas/", "Estruturas de dados próprias: pilha encadeada, heap, merge sort, busca binária"],
                ["app/ia/", "Componente de IA: interface Classificador, KNN e Naive Bayes, avaliação"],
                ["app/servicos/", "Transacao (gerenciador de contexto) e GravadorEmSegundoPlano (thread + fila)"],
                ["app/repositorio.py", "Persistência: interface Repositorio, RepositorioJson e RepositorioEmMemoria"],
                ["app/estado.py", "Estado do servidor: casa em memória, trava, gravador e classificador"],
                ["app/api.py, app/paginas.py", "Rotas da API JSON e das páginas HTML"],
                ["main.py", "Ponto de entrada (um único comando)"],
                ["tests/", "Testes automatizados (pytest)"],
                ["docs/", "UML inicial e final, este relatório e os scripts que os geram"],
            ],
            [4.2 * cm, 12.3 * cm],
        ),
    ]


def modelagem() -> list:
    return [
        P("2. Modelagem", "h1"),
        P(
            "Os diagramas completos estão no Apêndice A e em <font name='Courier'>docs/uml/</font> (SVG e PDF). "
            "Eles são gerados por <font name='Courier'>docs/ferramentas/gerar_uml.py</font>, então podem ser "
            "refeitos a cada mudança do código."
        ),
        P("2.1 UML inicial", "h2"),
        P(
            "A versão inicial corresponde à primeira versão do código (commit <font name='Courier'>e830d1a</font>, "
            "24/11/2026). O núcleo já estava definido: a <b>Casa</b> como objeto principal, composta por caixinhas, "
            "lançamentos e parcelamentos; a hierarquia <b>Caixinha</b> → ContaFixa, Variavel, Reserva; "
            "<b>Lancamento</b> → Gasto, Entrada; o padrão Command (<b>Acao</b> e oito ações concretas) guardado numa "
            "<b>Pilha</b> para o botão Desfazer; o <b>Repositorio</b> abstrato com implementação em JSON e em "
            "memória; e duas exceções (ErroDeNegocio e NaoEncontrado)."
        ),
        P("2.2 UML final e o que mudou", "h2"),
        P("A versão final mantém o núcleo e acrescenta o que faltava para cobrir toda a disciplina:"),
        *itens(
            "<b>Objetivo</b> (reserva com meta), criando o segundo nível de herança Caixinha → Reserva → Objetivo, "
            "com <font name='Courier'>super()</font> no construtor, em <font name='Courier'>dica()</font> e em "
            "<font name='Courier'>para_dict()</font>. A fábrica <font name='Courier'>Caixinha.criar</font> passou a "
            "aceitar argumentos extras, e o tipo novo entrou sem mudar nenhuma linha da Casa.",
            "Hierarquia de exceções com raiz própria (<b>ErroFinanca</b>) e <b>ErroDePersistencia</b> para falhas de E/S.",
            "<b>Interface Classificador</b> com duas implementações (KNN e Naive Bayes) e o valor <b>Sugestao</b>.",
            "<b>Transacao</b> (gerenciador de contexto que segura o Lock e desfaz tudo em caso de erro) e "
            "<b>GravadorEmSegundoPlano</b> (thread consumidora com Queue).",
            "<b>RemoverParcelamento</b>, nona ação desfazível, e os métodos especiais "
            "<font name='Courier'>__str__</font>, <font name='Courier'>__eq__</font>, <font name='Courier'>__lt__</font>, "
            "<font name='Courier'>__hash__</font> e <font name='Courier'>__len__</font> nas entidades.",
        ),
        P("2.3 Justificativas da modelagem", "h2"),
        *itens(
            "<b>Herança só onde há \"é um\":</b> uma Reserva <i>é uma</i> Caixinha; um Objetivo <i>é uma</i> Reserva "
            "(guarda dinheiro, não entra no ritmo de consumo) com uma meta a mais. Gasto e Entrada <i>são</i> lançamentos "
            "e diferem só no sinal.",
            "<b>Composição</b> entre Casa e caixinhas/lançamentos/parcelamentos: eles só existem dentro da casa e são "
            "gravados com ela. Resumo compõe suas LinhaCaixinha. <b>Agregação</b> entre LinhaCaixinha e Caixinha (a linha "
            "aponta para uma caixinha que existe por conta própria) e entre Estado e Repositorio/Classificador "
            "(recebidos de fora, podem ser trocados). Gasto tem <b>associação</b> 0..* → 0..1 com Caixinha.",
            "<b>Interfaces</b> (classes só com métodos abstratos) separam o \"o quê\" do \"como\": Repositorio "
            "(JSON ou memória), Classificador (KNN ou Naive Bayes) e Acao (nove operações desfazíveis).",
            "<b>Objetos de valor imutáveis</b> (<font name='Courier'>dataclass(frozen=True)</font>): Dinheiro, "
            "CicloFinanceiro, Parcela, Resumo e Sugestao não mudam depois de criados, então podem ser compartilhados "
            "entre threads sem trava.",
        ),
    ]


def conformidade(n_testes: int) -> list:
    m = "app/modelos/"
    linhas = [
        ["Item", "OK", "Onde (arquivo:linha / classe)"],
        [
            "≥ 8 classes de domínio com __init__ e métodos coesos",
            "Sim",
            "15 classes em app/modelos: Casa " + onde(m + "casa.py", r"^class Casa") + ", Caixinha " + onde(m + "caixinha.py", r"^class Caixinha")
            + ", ContaFixa, Variavel, Reserva, Objetivo " + onde(m + "caixinha.py", r"^class Objetivo") + ", Lancamento " + onde(m + "lancamento.py", r"^class Lancamento")
            + ", Gasto, Entrada, Parcelamento " + onde(m + "parcelamento.py", r"^class Parcelamento") + ", Parcela, Dinheiro "
            + onde(m + "dinheiro.py", r"^class Dinheiro") + ", CicloFinanceiro, Resumo, LinhaCaixinha",
        ],
        [
            "Encapsulamento com @property (e validações)",
            "Sim",
            "Caixinha.nome " + onde(m + "caixinha.py", r"@nome.setter") + " e Caixinha.aporte " + onde(m + "caixinha.py", r"@aporte.setter")
            + "; Objetivo.meta " + onde(m + "caixinha.py", r"@meta.setter") + "; Casa.dia_inicio_ciclo " + onde(m + "casa.py", r"@dia_inicio_ciclo.setter")
            + "; atributos internos _gastos, _historico, _pagamentos",
        ],
        [
            "__str__ e __repr__ (e outros métodos especiais)",
            "Sim",
            "Dinheiro.__str__/__add__/__sub__/__mul__/__bool__ " + onde(m + "dinheiro.py", r"def __add__") + "; Caixinha.__str__/__repr__/__eq__/__hash__ "
            + onde(m + "caixinha.py", r"def __str__") + "; Lancamento.__lt__ " + onde(m + "lancamento.py", r"def __lt__") + "; Parcelamento.__len__ "
            + onde(m + "parcelamento.py", r"def __len__") + "; Pilha.__len__/__iter__ " + onde("app/estruturas/pilha.py", r"def __iter__"),
        ],
        [
            "Composição e agregação/associação",
            "Sim",
            "Composição: Casa → caixinhas, gastos, entradas, parcelamentos, Pilha " + onde(m + "casa.py", r"self._caixinhas: dict")
            + "; Resumo → LinhaCaixinha. Agregação: Estado → Repositorio/Classificador " + onde("app/estado.py", r"self.classificador =")
            + ". Associação: Gasto.caixinha_id → Caixinha",
        ],
        [
            "Herança com ≥ 2 níveis e super()",
            "Sim",
            "Caixinha → Reserva → Objetivo " + onde(m + "caixinha.py", r"^class Objetivo\(Reserva\)") + ", super().__init__ "
            + onde(m + "caixinha.py", r"super\(\).__init__\(nome") + ", super().dica " + onde(m + "caixinha.py", r"super\(\).dica")
            + "; Exception → ErroFinanca → ErroDeNegocio → NaoEncontrado " + onde(m + "erros.py", r"^class NaoEncontrado"),
        ],
        [
            "Polimorfismo com sobrescrita (≥ 3 sobrescritas)",
            "Sim",
            "Coleção heterogênea de caixinhas em Casa.resumo " + onde(m + "casa.py", r"alocado \+= c.alocado_da_renda")
            + " (dica ×4, acumula_entre_ciclos ×3, alocado_da_renda, entra_no_ritmo); Casa.desfazer chama Acao.desfazer em 9 classes "
            + onde(m + "casa.py", r"acao.desfazer\(self\)") + "; Classificador.prever em avaliar() " + onde("app/ia/classificador.py", r"sugestao = classificador.prever"),
        ],
        [
            "Classe abstrata (abc) e interface implementada por 2+ classes",
            "Sim",
            "Abstratas com métodos concretos e abstratos: Caixinha, Lancamento. Interfaces (só abstratos): Repositorio "
            + onde("app/repositorio.py", r"^class Repositorio") + " (2 impl.), Classificador " + onde("app/ia/classificador.py", r"^class Classificador\(ABC\)")
            + " (2 impl.), Acao " + onde(m + "acoes.py", r"^class Acao") + " (9 impl.)",
        ],
        [
            "Hierarquia de exceções própria (≥ 3) e try/except/else/finally",
            "Sim",
            "ErroFinanca, ErroDeNegocio, NaoEncontrado, ErroDePersistencia " + onde(m + "erros.py", r"^class ErroFinanca")
            + "; try/except/else em RepositorioJson.carregar " + onde("app/repositorio.py", r"        else:") + "; finally em salvar "
            + onde("app/repositorio.py", r"finally:") + " e Transacao.__exit__ " + onde("app/servicos/transacao.py", r"finally:")
            + "; raise ... from " + onde("app/repositorio.py", r"from exc")
            + "; recuperação em Estado.__init__ " + onde("app/estado.py", r"except ErroDePersistencia"),
        ],
        [
            "Classe com __enter__/__exit__ usada em with",
            "Sim",
            "Transacao " + onde("app/servicos/transacao.py", r"def __enter__") + " usada em Estado.alterar " + onde("app/estado.py", r"with Transacao")
            + "; GravadorEmSegundoPlano " + onde("app/servicos/gravador.py", r"def __enter__") + "; with open em RepositorioJson "
            + onde("app/repositorio.py", r"with self.caminho.open"),
        ],
        [
            "Threads com sincronização (Lock/Queue)",
            "Sim",
            "Thread consumidora + Queue " + onde("app/servicos/gravador.py", r"threading.Thread\(") + "; Lock compartilhado "
            + onde("app/estado.py", r"threading.Lock\(\)") + "; encerramento com join " + onde("app/servicos/gravador.py", r"self._thread.join")
            + "; teste " + onde("tests/test_concorrencia.py", r"def test_muitas_threads"),
        ],
        [
            "Persistência em JSON/CSV com tratamento de erros",
            "Sim",
            "RepositorioJson " + onde("app/repositorio.py", r"^class RepositorioJson") + " (gravação atômica, cópia do arquivo corrompido, ErroDePersistencia); dados em dados/casa.json",
        ],
        ["≥ 12 testes automatizados passando", "Sim", f"{n_testes} testes em tests/ (ver Seção 7)"],
        ["UML inicial e final", "Sim", "docs/uml/uml-inicial.pdf e docs/uml/uml-final.pdf (+ SVG); Apêndice A"],
        ["README com instruções de execução", "Sim", "README.md (python main.py)"],
        ["Declaração de uso de IA", "Sim", "Seção 10 deste relatório"],
    ]
    return [
        P("3. Onde cada conteúdo da disciplina foi aplicado (Anexo B)", "h1"),
        P("Os números de linha abaixo são extraídos automaticamente do código quando o relatório é gerado."),
        tabela(linhas, [4.3 * cm, 1.1 * cm, 11.1 * cm]),
    ]


def decisoes() -> list:
    return [
        P("4. Decisões de projeto", "h1"),
        *itens(
            "<b>Dinheiro em centavos inteiros.</b> Em ponto flutuante, 0.1 + 0.2 dá 0.30000000000000004. A classe "
            "Dinheiro guarda <font name='Courier'>int</font> e sobrecarrega os operadores, então o resto do código "
            "faz contas como se fosse número, sem perder centavos.",
            "<b>Ciclo financeiro configurável.</b> O \"mês\" começa no dia escolhido (por exemplo, o dia do salário). "
            "CicloFinanceiro trata meses curtos (dia 31 vira 28/29 em fevereiro).",
            "<b>Desfazer com o padrão Command e uma pilha.</b> Cada operação é um objeto com executar() e desfazer(); a "
            "Casa empilha as ações executadas. Desfazer é desempilhar e chamar desfazer(), sem a Casa saber o tipo da ação.",
            "<b>Fábrica com registro automático.</b> <font name='Courier'>__init_subclass__</font> registra cada "
            "subclasse de Caixinha pelo tipo; ler do JSON ou criar pelo formulário escolhe a classe certa. Foi assim "
            "que Objetivo entrou sem alterar a Casa.",
            "<b>Transação \"tudo ou nada\".</b> Toda alteração vinda da interface passa por "
            "<font name='Courier'>with Transacao(...)</font>: se algo falhar no meio, as ações já feitas no bloco são "
            "desfeitas e a trava é sempre liberada.",
            "<b>Gravação em segundo plano (produtor–consumidor).</b> A requisição só agenda a gravação e responde; uma "
            "única thread grava. Vários pedidos acumulados viram uma gravação só, e a leitura da casa usa o mesmo Lock "
            "das alterações, então o arquivo nunca recebe um estado pela metade. A thread é encerrada no desligamento "
            "do servidor com sinal de parada + <font name='Courier'>join()</font>; ela é <i>daemon</i> só como "
            "segurança, para não travar o Python se o encerramento não for chamado.",
            "<b>Gravação atômica e recuperação.</b> O JSON é escrito num arquivo temporário e trocado com "
            "<font name='Courier'>os.replace</font>. Se o arquivo estiver corrompido, ele é renomeado (não se perde) e o "
            "sistema abre com uma casa vazia e um aviso na tela.",
        ),
    ]


def ia(n_ex: int, knn: float, nb: float, amostras: list) -> list:
    return [
        P("5. Componente de inteligência artificial", "h1"),
        P(
            "<b>Problema:</b> sugerir a caixinha de um gasto a partir da descrição. <b>Dados:</b> os pares "
            "(descrição, caixinha) dos gastos já lançados (<font name='Courier'>Casa.exemplos_de_treino</font>). "
            "<b>Pré-processamento:</b> minúsculas, remoção de acentos e números, palavras com 3+ letras "
            "(<font name='Courier'>palavras()</font>). As duas estratégias abaixo implementam a interface "
            "<font name='Courier'>Classificador</font> (treinar/prever) e foram escritas pela equipe, sem bibliotecas de ML."
        ),
        *itens(
            "<b>KNN (k = 3):</b> calcula a similaridade de Jaccard entre as palavras da descrição nova e de cada "
            "exemplo (palavras em comum ÷ total de palavras distintas) e faz votação ponderada entre os 3 mais parecidos. A confiança é a fração dos votos.",
            "<b>Naive Bayes multinomial:</b> estima P(caixinha) × produto de P(palavra | caixinha) com suavização de Laplace, "
            "em escala logarítmica; a confiança é a probabilidade normalizada (softmax).",
        ),
        P(
            "Se a confiança fica abaixo de 50% (<font name='Courier'>CONFIANCA_MINIMA</font>) ou nenhuma palavra é "
            "conhecida, não há sugestão e o gasto fica sem caixinha. Na tela de gastos a opção padrão é "
            "\"Escolher com IA\"; a API expõe <font name='Courier'>/api/ia/sugestao</font> e "
            "<font name='Courier'>/api/ia/avaliacao</font>."
        ),
        P(
            f"<b>Avaliação</b> (validação \"deixa um de fora\" sobre os {n_ex} gastos com caixinha dos dados de "
            f"exemplo): KNN acertou <b>{knn:.1%}</b> e Naive Bayes <b>{nb:.1%}</b>. Por isso o KNN é a estratégia "
            "padrão; ele também é mais fácil de explicar (\"parecido com estes gastos\"). Exemplos:"
        ),
        tabela([["Descrição nova", "KNN", "Naive Bayes"], *[list(a) for a in amostras]], [6 * cm, 5.2 * cm, 5.3 * cm]),
    ]


def threads_e_testes(log: str, por_arquivo: dict, total: int, falhas: int, versao: str) -> list:
    linhas = [["Arquivo de teste", "Testes"], *[[k, str(v)] for k, v in por_arquivo.items()], ["<b>Total</b>", f"<b>{total}</b>"]]
    return [
        P("6. Threads e sincronização", "h1"),
        P(
            "O servidor atende cada requisição numa thread do seu pool. Todas as alterações passam por "
            "<font name='Courier'>Estado.alterar</font>, que abre uma Transacao (adquire o Lock); depois a gravação é "
            "pedida à thread <i>gravador</i> pela Queue. O log abaixo foi gerado ao montar este relatório: quatro "
            "threads (ana, bruno, carla, davi) são liberadas juntas por uma <font name='Courier'>Barrier</font>, "
            "cada uma lança um gasto, e a thread gravador junta os pedidos e grava."
        ),
        Preformatted(log.strip(chr(10)), E["codigo"]),
        P(
            "O teste <font name='Courier'>test_muitas_threads_alterando_ao_mesmo_tempo</font> repete a ideia com 30 "
            "threads e confere, de forma determinística, que os 30 gastos estão na casa, no histórico e no arquivo, "
            "com a soma exata. Sem o Lock, duas inserções simultâneas na lista ordenada poderiam se sobrepor."
        ),
        KeepTogether(
            [
                P("7. Resultados dos testes", "h2"),
                P(
                    f"Comando: <font name='Courier'>pytest</font> ({versao}). Resultado: <b>{total - falhas} de {total} "
                    f"testes passando</b>. Há casos de exceção (valores inválidos, itens inexistentes, JSON corrompido, falha "
                    "de gravação, transação cancelada) e o teste de concorrência descrito acima."
                ),
                P("Testes por arquivo: " + "; ".join(f"<font name='Courier' size='8.5'>{k}</font> ({v})" for k, v in por_arquivo.items()) + "."),
            ]
        ),
    ]


def limitacoes_tarefas_ia() -> list:
    return [
        P("8. Limitações", "h1"),
        *itens(
            "Uma casa por instalação e sem login: quem abre o endereço pode alterar os dados.",
            "Persistência em um único arquivo JSON, regravado inteiro a cada alteração e de forma assíncrona (se o "
            "processo for morto logo após uma alteração, ela pode não chegar ao disco); serve para uma casa, não para muitos usuários.",
            "O histórico do Desfazer fica só na memória (reiniciar o servidor o zera) e não há \"refazer\".",
            "A IA depende do histórico: numa casa nova não há sugestão, e ela não entende sinônimos que nunca apareceram "
            "(\"mercadinho\" não é associado a \"supermercado\").",
            "Parcelas pagas não viram gastos automaticamente; o saldo acumulado das reservas entre ciclos não é calculado.",
        ),
        P("9. Divisão de tarefas por integrante", "h1"),
        P("Todos programaram. Cada integrante ficou responsável por uma parte do sistema:"),
        tabela(
            [
                ["Integrante", "Papel(is)", "Principais contribuições (arquivos)"],
                [
                    "Vinícius Borelli",
                    "Coordenação do projeto; núcleo do domínio; interface web",
                    "Classes do domínio: Casa, Caixinha e subclasses (ContaFixa, Variavel, Reserva, Objetivo), "
                    "Lancamento/Gasto/Entrada, Dinheiro, CicloFinanceiro, Parcelamento (app/modelos/); "
                    "API e páginas web (app/api.py, app/paginas.py, app/templates/); ponto de entrada (main.py)",
                ],
                [
                    "Arthur Lopes",
                    "Estruturas de dados; componente de IA; testes e qualidade",
                    "Pilha, fila de prioridade, merge sort e busca binária (app/estruturas/); padrão Command e "
                    "Desfazer (app/modelos/acoes.py); classificadores KNN e Naive Bayes (app/ia/); "
                    "testes automatizados (tests/)",
                ],
                [
                    "Mauricio Nimer",
                    "Robustez e concorrência; modelagem/UML; documentação",
                    "Hierarquia de exceções (app/modelos/erros.py); persistência em JSON (app/repositorio.py); "
                    "Transacao e gravação em segundo plano com threads (app/servicos/, app/estado.py); "
                    "diagramas UML, relatório e README (docs/)",
                ],
            ],
            [3.2 * cm, 4.3 * cm, 9 * cm],
        ),
        P("10. Declaração de uso de ferramentas de IA", "h1"),
        P(
            "A equipe utilizou ferramentas de IA generativa (o assistente <b>Claude Code</b>, da Anthropic) de duas formas:"
        ),
        *itens(
            "<b>Produção dos documentos:</b> os diagramas UML (inicial e final) e este relatório foram feitos com "
            "apoio de IA, a partir do código do projeto.",
            "<b>Programação assistida por IA:</b> durante o desenvolvimento, a IA foi usada como apoio na "
            "documentação do código (docstrings e README) e na revisão do código.",
        ),
        P(
            "Todo o conteúdo gerado com apoio de IA foi revisado pela equipe, e cada integrante é capaz de explicar "
            "e modificar as partes do código que lhe foram atribuídas."
        ),
    ]


def apendice_uml() -> list:
    from reportlab.graphics.shapes import Drawing as _D
    from reportlab.platypus import Flowable

    class Figura(Flowable):
        def __init__(self, desenho: _D, largura: float, altura: float) -> None:
            super().__init__()
            self.d = desenho
            self.escala = min(largura / desenho.width, altura / desenho.height)
            self.width, self.height = desenho.width * self.escala, desenho.height * self.escala

        def draw(self) -> None:
            self.canv.saveState()
            self.canv.scale(self.escala, self.escala)
            from reportlab.graphics import renderPDF

            renderPDF.draw(self.d, self.canv, 0, 0)
            self.canv.restoreState()

    larg, alt = landscape(A4)[0] - 2.2 * cm, landscape(A4)[1] - 3.4 * cm
    partes: list = [NextPageTemplate("paisagem"), PageBreak()]
    diagramas = [
        ("A.1 — UML inicial", gerar_uml.inicial()),
        ("A.2 — UML final (1/3): domínio", gerar_uml.final_dominio()),
        ("A.3 — UML final (2/3): ações e estruturas de dados", gerar_uml.final_acoes()),
        ("A.4 — UML final (3/3): serviços, IA, persistência e exceções", gerar_uml.final_servicos()),
    ]
    for i, (titulo, dg) in enumerate(diagramas):
        partes += [
            P(f"Apêndice {titulo}", "legenda"),
            Figura(dg.desenhar(), larg, alt),
        ]
        if i < len(diagramas) - 1:
            partes.append(PageBreak())
    return partes


# ============================================================================
# Montagem do PDF
# ============================================================================


def rodape(canvas, doc) -> None:
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setFont(FONTE, 8)
    canvas.setFillColor(CINZA)
    largura = canvas._pagesize[0]
    canvas.drawString(1.8 * cm, 1.1 * cm, "Finança da Casa · Relatório técnico · Programação Orientada a Objetos")
    canvas.drawRightString(largura - 1.8 * cm, 1.1 * cm, f"{doc.page}")
    canvas.restoreState()


def main() -> None:
    print("Rodando testes…")
    por_arquivo, total, falhas, versao = rodar_testes()
    print("Avaliando IA…")
    n_ex, knn, nb, amostras = avaliar_ia()
    print("Capturando log de threads…")
    log = log_de_threads()

    doc = BaseDocTemplate(
        str(SAIDA),
        pagesize=A4,
        title="Finança da Casa — Relatório técnico",
        author=", ".join(EQUIPE),
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.7 * cm,
        bottomMargin=1.8 * cm,
    )
    retrato = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="retrato")
    lw, lh = landscape(A4)
    paisagem = Frame(1 * cm, 1.4 * cm, lw - 2 * cm, lh - 2.2 * cm, id="paisagem")
    doc.addPageTemplates(
        [
            PageTemplate(id="retrato", frames=[retrato], onPage=rodape, pagesize=A4),
            PageTemplate(id="paisagem", frames=[paisagem], onPage=rodape, pagesize=landscape(A4)),
        ]
    )
    historia = [
        *capa(),
        *introducao(),
        *modelagem(),
        *conformidade(total),
        *decisoes(),
        *ia(n_ex, knn, nb, amostras),
        *threads_e_testes(log, por_arquivo, total, falhas, versao),
        *limitacoes_tarefas_ia(),
        *apendice_uml(),
    ]
    doc.build(historia)
    print(f"{SAIDA.relative_to(RAIZ)} — {total - falhas}/{total} testes, KNN {knn:.1%}, NB {nb:.1%}")


if __name__ == "__main__":
    main()
