"""Gera o documento sobre Padrões de Projeto (docs/padroes-de-projeto.pdf).

Uso (na raiz do projeto):

    pip install -r requirements-docs.txt
    python docs/ferramentas/gerar_padroes.py

Os números de linha e os trechos de código são lidos do próprio código-fonte,
então o documento continua certo se o código mudar.
"""

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))

from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import (  # noqa: E402
    BaseDocTemplate,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from uml import FONTE, FONTE_B, FONTE_I  # noqa: E402  (registra as fontes)

SAIDA = RAIZ / "docs" / "padroes-de-projeto.pdf"
EQUIPE = ["Vinícius Borelli", "Arthur Lopes", "Mauricio Nimer"]
REPOSITORIO = "https://github.com/vinicera/financa-da-casa-"

AZUL = colors.HexColor("#0b69a3")
CINZA = colors.HexColor("#616e7c")
FUNDO = colors.HexColor("#f0f4f8")

E = {
    "corpo": ParagraphStyle("corpo", fontName=FONTE, fontSize=10, leading=14.2, alignment=TA_JUSTIFY, spaceAfter=6),
    "h1": ParagraphStyle("h1", fontName=FONTE_B, fontSize=15, leading=19, textColor=AZUL, spaceBefore=12, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName=FONTE_B, fontSize=11.5, leading=15, spaceBefore=6, spaceAfter=4),
    "celula": ParagraphStyle("celula", fontName=FONTE, fontSize=8.6, leading=11),
    "celula_b": ParagraphStyle("celula_b", fontName=FONTE_B, fontSize=8.6, leading=11),
    "codigo": ParagraphStyle("codigo", fontName="Courier", fontSize=7.2, leading=9, backColor=FUNDO, borderPadding=6, spaceBefore=4, spaceAfter=12),
    "lista": ParagraphStyle("lista", fontName=FONTE, fontSize=10, leading=14, leftIndent=14, bulletIndent=4, spaceAfter=2),
    "capa_t": ParagraphStyle("capa_t", fontName=FONTE_B, fontSize=28, leading=34, textColor=AZUL, alignment=TA_CENTER),
    "capa_s": ParagraphStyle("capa_s", fontName=FONTE, fontSize=12, leading=17, alignment=TA_CENTER, textColor=CINZA),
    "capa_c": ParagraphStyle("capa_c", fontName=FONTE, fontSize=11, leading=16, alignment=TA_CENTER),
    "esquerda": ParagraphStyle("esquerda", fontName=FONTE, fontSize=10, leading=14.2, spaceAfter=6),
    "nota": ParagraphStyle("nota", fontName=FONTE_I, fontSize=8.8, leading=12, textColor=CINZA, spaceAfter=6),
}


def P(texto: str, estilo: str = "corpo") -> Paragraph:
    return Paragraph(texto, E[estilo])


def itens(*textos: str) -> list[Paragraph]:
    return [Paragraph(t, E["lista"], bulletText="•") for t in textos]


def tabela(linhas: list[list], larguras: list[float]) -> Table:
    dados = [[P(c, "celula_b" if i == 0 else "celula") for c in linha] for i, linha in enumerate(linhas)]
    t = Table(dados, colWidths=larguras, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bcccdc")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9eaf7")),
            ]
        )
    )
    return t


# ============================================================================
# Informações tiradas do próprio código
# ============================================================================


def _linhas(arquivo: str) -> list[str]:
    return (RAIZ / arquivo).read_text(encoding="utf-8").splitlines()


def linha(arquivo: str, padrao: str) -> int:
    for n, texto in enumerate(_linhas(arquivo), 1):
        if re.search(padrao, texto):
            return n
    raise ValueError(f"Não achei {padrao!r} em {arquivo}")


def onde(arquivo: str, padrao: str) -> str:
    """``app/x.py:42`` em fonte monoespaçada."""
    return f"<font name='Courier' size='8.4'>{arquivo}:{linha(arquivo, padrao)}</font>"


def trecho(arquivo: str, inicio: str, quantidade: int, pular: tuple[str, ...] = (), antes: int = 0) -> Preformatted:
    """``quantidade`` linhas a partir da que casa com ``inicio`` (sem docstrings de uma linha)."""
    todas = _linhas(arquivo)
    n = linha(arquivo, inicio) - 1 - antes
    escolhidas = []
    for texto in todas[n:]:
        if len(escolhidas) == quantidade:
            break
        if any(re.search(p, texto) for p in pular):
            continue
        # A fonte Courier não tem emoji: mostra o mesmo valor como escape do Python.
        escolhidas.append(texto.replace("\U0001f4e6", "\\U0001f4e6"))
    cabecalho = f"# {arquivo}, a partir da linha {n + 1}"
    return Preformatted("\n".join([cabecalho, *escolhidas]), E["codigo"])


# ============================================================================
# Seções
# ============================================================================


def capa() -> list:
    return [
        Spacer(1, 2 * cm),
        P("UNIVERSIDADE FEDERAL DE CATALÃO · INSTITUTO DE MATEMÁTICA E TECNOLOGIA", "capa_s"),
        P("Bacharelado em Inteligência Artificial · Programação Orientada a Objetos (Python)", "capa_s"),
        Spacer(1, 3 * cm),
        P("Padrões de Projeto no Finança da Casa", "capa_t"),
        Spacer(1, 0.5 * cm),
        P("Como e por que cada padrão foi aplicado no trabalho final do grupo", "capa_s"),
        Spacer(1, 3 * cm),
        P("<b>Participantes</b>", "capa_c"),
        *[P(nome, "capa_c") for nome in EQUIPE],
        Spacer(1, 1 * cm),
        P("<b>Docente:</b> Prof. Dr. Márcio de Souza Dias", "capa_c"),
        P(f'<b>Repositório no GitHub:</b> <link href="{REPOSITORIO}" color="#0b69a3">{REPOSITORIO}</link>', "capa_c"),
        Spacer(1, 2.5 * cm),
        P("Catalão, 8 de dezembro de 2026", "capa_c"),
        PageBreak(),
    ]


def introducao() -> list:
    return [
        P("1. Introdução", "h1"),
        P(
            "O <b>Finança da Casa</b> é um sistema web em Python para controlar as finanças de uma casa compartilhada. "
            "O dinheiro é separado em <b>caixinhas</b> (Mercado, Aluguel, Viagem...), os gastos e entradas são lançados "
            "em ciclos mensais, as compras parceladas são acompanhadas e uma IA própria sugere a caixinha de cada gasto "
            "pela descrição."
        ),
        P(
            "Padrões de projeto são soluções conhecidas para problemas que se repetem no desenvolvimento orientado a "
            "objetos. Este documento mostra os padrões usados no projeto. Para cada um apresentamos o problema que "
            "tínhamos, a solução, as classes envolvidas, o arquivo e a linha onde está no código e um trecho real. "
            "Nenhum padrão foi colocado só para constar: cada um resolve uma necessidade concreta do sistema."
        ),
        P("1.1 Resumo dos padrões aplicados", "h2"),
        tabela(
            [
                ["Padrão", "Categoria", "Onde no projeto", "Para que serve aqui"],
                ["Command", "Comportamental", "app/modelos/acoes.py", "Botão Desfazer: cada operação sabe se reverter."],
                ["Strategy", "Comportamental", "app/ia/classificador.py", "Trocar a IA (KNN ou Naive Bayes) sem mexer na Casa."],
                ["Template Method", "Comportamental", "app/modelos/caixinha.py", "Regras comuns na classe base; cada tipo de caixinha completa os passos dele."],
                ["Factory Method (com registro)", "Criacional", "app/modelos/caixinha.py", "Criar a subclasse certa de Caixinha pelo tipo, inclusive ao ler o JSON."],
                ["Repository", "Arquitetural", "app/repositorio.py", "Esconder onde os dados ficam (arquivo JSON ou memória)."],
                ["Produtor–Consumidor", "Concorrência", "app/servicos/gravador.py", "Gravar no disco numa thread separada, sem travar a página."],
                ["Transação com gerenciador de contexto", "Comportamental", "app/servicos/transacao.py", "Alterar a casa com trava e regra de tudo ou nada."],
            ],
            [3.7 * cm, 3.3 * cm, 4.1 * cm, 6.3 * cm],
        ),
        Spacer(1, 6),
        P(
            "Classificação conforme o catálogo do livro <i>Design Patterns</i> (Gamma, Helm, Johnson e Vlissides, "
            "1994), para Command, Strategy, Template Method e Factory Method. Repository vem de Martin Fowler "
            "(<i>Patterns of Enterprise Application Architecture</i>, 2002), e Produtor–Consumidor é um padrão clássico "
            "de programação concorrente.",
            "nota",
        ),
    ]


def secao(numero: str, nome: str, problema: str, solucao: str, participantes: list[str], codigo: Preformatted, beneficios: list[str]) -> list:
    return [
        KeepTogether([P(f"{numero}. {nome}", "h1"), P("<b>Problema.</b> " + problema[0].upper() + problema[1:])]),
        P("<b>Solução.</b> " + solucao[0].upper() + solucao[1:]),
        P("Participantes", "h2"),
        *itens(*participantes),
        Spacer(1, 4),
        KeepTogether([P("Trecho do código", "h2"), codigo]),
        P("Por que valeu a pena", "h2"),
        *itens(*beneficios),
    ]


def command() -> list:
    a, c = "app/modelos/acoes.py", "app/modelos/casa.py"
    return secao(
        "2",
        "Command",
        "o usuário precisa poder desfazer a última coisa que fez, seja ela lançar um gasto, apagar uma entrada, criar "
        "uma caixinha ou pagar uma parcela. Se a Casa tivesse que saber desfazer cada tipo de operação, ela viraria "
        "um grande <i>if/elif</i> que cresce a cada funcionalidade nova.",
        "cada operação que muda os dados vira um <b>objeto</b> com dois métodos, <i>executar()</i> e <i>desfazer()</i>. "
        "A Casa executa a ação e a guarda numa <b>pilha</b> (estrutura própria, <i>app/estruturas/pilha.py</i>). O "
        "Desfazer desempilha a última ação e chama <i>desfazer()</i> nela. Graças ao polimorfismo, a Casa não precisa "
        "saber qual ação está revertendo.",
        [
            f"<b>Command (interface):</b> classe abstrata <i>Acao</i>, {onde(a, r'^class Acao')}.",
            "<b>Comandos concretos:</b> AdicionarGasto, RemoverGasto, AdicionarEntrada, RemoverEntrada, AdicionarCaixinha, "
            "RemoverCaixinha, AdicionarParcelamento, RemoverParcelamento e PagarParcela, todos em <i>acoes.py</i>.",
            f"<b>Invocador:</b> <i>Casa.executar()</i> e <i>Casa.desfazer()</i>, {onde(c, r'def executar\(self, acao')}.",
            "<b>Receptor:</b> a própria <i>Casa</i>, pelos métodos internos <i>_inserir_gasto</i>, <i>_retirar_gasto</i> etc.",
        ],
        trecho(c, r"def executar\(self, acao", 12, pular=(r'"""',)),
        [
            "Uma operação nova é só mais uma subclasse de Acao; a Casa e o botão Desfazer não mudam.",
            "A mesma pilha é reaproveitada pela Transacao (Seção 8) para cancelar um bloco inteiro de operações.",
            "Pilha (LIFO) e não fila: desfazendo da última para a primeira, o sistema sempre volta a um estado que já existiu.",
        ],
    )


def strategy() -> list:
    ia, c = "app/ia/classificador.py", "app/modelos/casa.py"
    return secao(
        "3",
        "Strategy",
        "a sugestão de caixinha por IA pode ser feita de mais de um jeito. Implementamos dois algoritmos, KNN "
        "(vizinhos mais próximos) e Naive Bayes (probabilidade), e queríamos comparar os dois e escolher o melhor "
        "sem reescrever a Casa nem as telas.",
        "os dois algoritmos implementam a mesma <b>interface</b> <i>Classificador</i>, com <i>treinar()</i> e "
        "<i>prever()</i>. A Casa recebe o classificador como parâmetro e só chama esses dois métodos. Qual estratégia "
        "é usada é decidido fora dela, no <i>Estado</i> do servidor (KNN por padrão, porque acertou mais nos dados "
        "de exemplo).",
        [
            f"<b>Strategy (interface):</b> <i>Classificador</i>, {onde(ia, r'^class Classificador\(ABC')}.",
            f"<b>Estratégias concretas:</b> <i>ClassificadorKNN</i> {onde(ia, r'^class ClassificadorKNN')} e "
            f"<i>ClassificadorNaiveBayes</i> {onde(ia, r'^class ClassificadorNaiveBayes')}.",
            f"<b>Contexto:</b> <i>Casa.sugerir_caixinha()</i>, {onde(c, r'def sugerir_caixinha')}.",
            f"<b>Quem escolhe a estratégia:</b> <i>Estado.__init__</i>, {onde('app/estado.py', r'ClassificadorKNN\(k=3\)')}.",
        ],
        trecho(c, r"def sugerir_caixinha", 7, pular=(r'"""',)),
        [
            "Trocar de algoritmo é trocar o objeto passado; nenhuma linha da Casa muda.",
            "A rota /api/ia/avaliacao roda as duas estratégias nos mesmos dados e compara a acurácia "
            f"({onde('app/api.py', r'def avaliar_classificadores')}).",
            "Nos testes dá para usar uma estratégia de mentira, previsível, sem depender de dados reais.",
        ],
    )


def template_method() -> list:
    cx = "app/modelos/caixinha.py"
    return secao(
        "4",
        "Template Method",
        "existem quatro tipos de caixinha (ContaFixa, Variavel, Reserva e Objetivo). Elas têm muita coisa em comum "
        "(nome, aporte, quanto sobrou, conversão para JSON), mas algumas regras mudam de um tipo para outro: se o "
        "saldo passa para o próximo mês, que dica mostrar e quais campos extras guardar.",
        "a classe abstrata <i>Caixinha</i> implementa o algoritmo comum e deixa <b>ganchos</b> (métodos abstratos ou "
        "com comportamento padrão) para as subclasses completarem. Por exemplo, <i>de_dict()</i> monta a caixinha a "
        "partir do JSON e chama o gancho <i>_extras_de_dict()</i>. A base devolve nada, e <i>Objetivo</i> sobrescreve "
        "para ler a meta. Já o resumo do ciclo chama <i>acumula_entre_ciclos()</i> e <i>dica()</i> sem saber o tipo.",
        [
            f"<b>Classe abstrata:</b> <i>Caixinha</i>, {onde(cx, r'^class Caixinha\(ABC')}.",
            f"<b>Ganchos abstratos:</b> <i>acumula_entre_ciclos()</i> {onde(cx, r'def acumula_entre_ciclos')} e "
            f"<i>dica()</i> {onde(cx, r'def dica')}.",
            f"<b>Gancho com padrão:</b> <i>_extras_de_dict()</i> {onde(cx, r'def _extras_de_dict')}, sobrescrito em Objetivo.",
            "<b>Classes concretas:</b> ContaFixa, Variavel, Reserva e Objetivo (Objetivo herda de Reserva: dois níveis).",
        ],
        trecho(cx, r"def _extras_de_dict\(cls, dados", 17, pular=(r'"""',), antes=1),
        [
            "A lógica comum fica num lugar só; cada subclasse escreve apenas o que é diferente nela.",
            f"O resumo do ciclo trata todas as caixinhas do mesmo jeito ({onde('app/modelos/casa.py', r'c.acumula_entre_ciclos\(\)')}).",
        ],
    )


def factory() -> list:
    cx = "app/modelos/caixinha.py"
    return secao(
        "5",
        "Factory Method com registro de subclasses",
        "a caixinha é criada a partir de um texto: o tipo escolhido no formulário (\"reserva\", \"objetivo\"...) ou o "
        "campo <i>tipo</i> gravado no JSON. Escrever <i>if tipo == \"reserva\": Reserva(...)</i> em vários lugares "
        "obrigaria a mexer em todos eles a cada tipo novo.",
        "a própria classe <i>Caixinha</i> tem métodos de fábrica (<i>criar()</i> e <i>de_dict()</i>) que procuram a "
        "subclasse certa num <b>registro</b>. Cada subclasse se registra sozinha quando é definida, pelo gancho "
        "<i>__init_subclass__</i> do Python. Um tipo desconhecido gera <i>ErroDeNegocio</i>, uma exceção do projeto.",
        [
            f"<b>Registro:</b> <i>Caixinha._registro</i> e <i>__init_subclass__</i>, {onde(cx, r'def __init_subclass__')}.",
            f"<b>Fábricas:</b> <i>Caixinha.criar()</i> {onde(cx, r'def criar\(')} e <i>Caixinha.de_dict()</i> {onde(cx, r'def de_dict')}.",
            f"<b>Quem usa:</b> <i>Casa.criar_caixinha()</i> {onde('app/modelos/casa.py', r'Caixinha.criar\(')} e a leitura "
            f"do JSON {onde('app/modelos/casa.py', r'Caixinha.de_dict\(')}.",
        ],
        trecho(cx, r"_registro: ClassVar", 7),
        [
            "Para criar um tipo novo de caixinha basta escrever a subclasse; formulário e JSON passam a aceitá-lo sozinhos.",
            f"A lista de tipos da tela vem do registro (<i>tipos_disponiveis()</i>, {onde(cx, r'def tipos_disponiveis')}).",
        ],
    )


def repository() -> list:
    r = "app/repositorio.py"
    return secao(
        "6",
        "Repository",
        "a casa precisa ser salva e carregada. Nos testes não queremos escrever em disco, e no futuro poderíamos "
        "trocar o arquivo por um banco de dados.",
        "uma <b>interface</b> <i>Repositorio</i> com <i>carregar()</i> e <i>salvar()</i>, e duas implementações: "
        "<i>RepositorioJson</i> (arquivo, com <i>with open</i>, gravação segura e tratamento de erros de E/S) e "
        "<i>RepositorioEmMemoria</i> (para os testes). O resto do sistema só conhece a interface; quem decide qual "
        "usar é <i>criar_app()</i>, que recebe o repositório por parâmetro (injeção de dependência).",
        [
            f"<b>Interface:</b> <i>Repositorio</i>, {onde(r, r'^class Repositorio\(ABC')}.",
            f"<b>Implementações:</b> <i>RepositorioJson</i> {onde(r, r'^class RepositorioJson')} e "
            f"<i>RepositorioEmMemoria</i> {onde(r, r'^class RepositorioEmMemoria')}.",
            f"<b>Onde se escolhe:</b> <i>criar_app()</i>, {onde('app/main.py', r'def criar_app')}.",
        ],
        trecho(r, r"^class Repositorio\(ABC", 10),
        [
            "Os testes rodam rápido e sem arquivos, usando RepositorioEmMemoria.",
            "Erros de leitura e gravação viram ErroDePersistencia, com a causa encadeada por <i>raise ... from</i>.",
        ],
    )


def produtor_consumidor() -> list:
    g = "app/servicos/gravador.py"
    return secao(
        "7",
        "Produtor–Consumidor",
        "gravar o JSON a cada clique deixaria a página esperando o disco, e o servidor atende várias requisições ao "
        "mesmo tempo, em threads diferentes.",
        "as requisições (<b>produtoras</b>) só colocam um pedido numa <i>queue.Queue</i> e respondem na hora. Uma "
        "única thread <b>consumidora</b> tira os pedidos e grava. Se vários pedidos chegarem juntos, uma gravação só "
        "atende todos. A leitura da casa usa o mesmo <i>Lock</i> das alterações, então o arquivo nunca recebe uma "
        "casa pela metade. O encerramento é limpo: um sinal de parada na fila e <i>join()</i>.",
        [
            f"<b>Fila:</b> <i>queue.Queue</i>, {onde(g, r'self._fila: queue.Queue')}.",
            f"<b>Produtor:</b> <i>agendar()</i>, {onde(g, r'def agendar')}.",
            f"<b>Consumidor:</b> <i>_trabalhar()</i>, rodando na thread \"gravador\", {onde(g, r'def _trabalhar')}.",
        ],
        trecho(g, r"def _trabalhar", 17),
        [
            "A resposta da página não depende da velocidade do disco.",
            f"Há um teste de concorrência determinístico com várias threads ({onde('tests/test_concorrencia.py', r'def test_muitas_threads')}).",
        ],
    )


def transacao() -> list:
    t = "app/servicos/transacao.py"
    return secao(
        "8",
        "Transação com gerenciador de contexto (with)",
        "algumas alterações têm várias etapas. Se uma etapa falhar no meio, a casa não pode ficar meio alterada, e "
        "outra thread não pode mexer nela enquanto isso.",
        "a classe <i>Transacao</i> é um gerenciador de contexto. Em <i>__enter__</i> ela pega o <i>Lock</i> e anota "
        "o tamanho da pilha de ações. Em <i>__exit__</i>, se houve erro, desfaz todas as ações feitas dentro do bloco "
        "usando o Command da Seção 2 (tudo ou nada). Em qualquer caso, devolve a trava no <i>finally</i>. Toda "
        "alteração do servidor passa por ela em <i>Estado.alterar()</i>.",
        [
            f"<b>Gerenciador de contexto:</b> <i>Transacao</i>, {onde(t, r'^class Transacao')}.",
            f"<b>Uso com with:</b> <i>Estado.alterar()</i>, {onde('app/estado.py', r'with Transacao')}.",
            "<b>Colabora com:</b> a pilha de ações do padrão Command, usada para desfazer.",
        ],
        trecho(t, r"def __exit__", 19),
        [
            "Ou a operação inteira vale, ou nada muda: a casa nunca fica num estado inconsistente.",
            "O <i>with</i> garante que a trava é devolvida mesmo se acontecer uma exceção.",
        ],
    )


def fechamento() -> list:
    return [
        P("9. Padrões que avaliamos e não usamos", "h1"),
        *itens(
            "<b>Singleton:</b> o servidor precisa de um único <i>Estado</i>, mas preferimos criá-lo uma vez em "
            "<i>criar_app()</i> e passá-lo adiante. Assim cada teste cria o seu, sem estado global escondido.",
            "<b>Observer:</b> a interface é web e cada página consulta os dados ao abrir; não há componentes que "
            "precisem ser avisados de mudanças em tempo real, então o padrão só adicionaria complexidade.",
        ),
        P("10. Conclusão", "h1"),
        P(
            "Os padrões apareceram como resposta a necessidades reais do Finança da Casa. <b>Command</b> deu o "
            "Desfazer, <b>Strategy</b> permitiu ter duas IAs intercambiáveis, <b>Template Method</b> e <b>Factory "
            "Method</b> organizaram a hierarquia de caixinhas, <b>Repository</b> separou o domínio da persistência, e "
            "<b>Produtor–Consumidor</b> com a <b>Transação</b> tornaram o acesso concorrente seguro. Os padrões também "
            "se apoiam: a Transação reaproveita a pilha do Command, e o Gravador usa a interface do Repository."
        ),
        P(
            f'O código completo, com testes, UML e relatório técnico, está em <link href="{REPOSITORIO}" '
            f'color="#0b69a3">{REPOSITORIO}</link>.',
            "esquerda",
        ),
        P("11. Participantes e uso de IA", "h1"),
        tabela(
            [
                ["Integrante", "Parte no projeto"],
                ["Vinícius Borelli", "Coordenação, núcleo do domínio (app/modelos) e interface web."],
                ["Arthur Lopes", "Estruturas de dados, componente de IA (app/ia) e testes."],
                ["Mauricio Nimer", "Exceções, persistência, threads (app/servicos), UML e documentação."],
            ],
            [4.5 * cm, 12.9 * cm],
        ),
        Spacer(1, 8),
        P(
            "<b>Declaração de uso de IA.</b> A equipe utilizou IA generativa (Claude Code, da Anthropic) como apoio "
            "na redação deste documento e na revisão do código. Os trechos e as referências de arquivo e linha foram "
            "extraídos automaticamente do código-fonte do projeto."
        ),
    ]


def rodape(canvas, doc) -> None:
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setFont(FONTE, 8)
    canvas.setFillColor(CINZA)
    largura = canvas._pagesize[0]
    canvas.drawString(1.8 * cm, 1.1 * cm, "Finança da Casa · Padrões de Projeto · Programação Orientada a Objetos")
    canvas.drawRightString(largura - 1.8 * cm, 1.1 * cm, f"{doc.page}")
    canvas.restoreState()


def main() -> None:
    doc = BaseDocTemplate(
        str(SAIDA),
        pagesize=A4,
        title="Finança da Casa — Padrões de Projeto",
        author=", ".join(EQUIPE),
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.7 * cm,
        bottomMargin=1.8 * cm,
    )
    doc.addPageTemplates([PageTemplate(id="retrato", frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height)], onPage=rodape)])
    doc.build(
        [
            *capa(),
            *introducao(),
            *command(),
            *strategy(),
            *template_method(),
            *factory(),
            *repository(),
            *produtor_consumidor(),
            *transacao(),
            *fechamento(),
        ]
    )
    print(f"{SAIDA.relative_to(RAIZ)} gerado.")


if __name__ == "__main__":
    main()
