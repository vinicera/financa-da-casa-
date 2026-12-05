"""Gera os diagramas de classes UML do projeto (inicial e final).

Uso (na raiz do projeto):

    pip install -r requirements-docs.txt
    python docs/ferramentas/gerar_uml.py

Saída em ``docs/uml/``: um SVG por folha e um PDF com todas as folhas.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from uml import Classe, Diagrama, Ligacao, Nota, exportar  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
PASTA = RAIZ / "docs" / "uml"


def _abaixo(c: Classe, gap: float = 50) -> float:
    return c.y + c.altura + gap


def _direita(c: Classe, gap: float = 40) -> float:
    c.medir()
    return c.x + c.largura + gap


def _por_nome(classes: list[Classe]) -> dict[str, Classe]:
    return {c.nome: c for c in classes}


# ============================================================================
# FINAL — folha 1: domínio
# ============================================================================


def final_dominio() -> Diagrama:
    casa = Classe(
        "Casa",
        [
            "+ nome: str",
            "# _dia_inicio_ciclo: int",
            "# _caixinhas: dict[str, Caixinha]",
            "# _gastos: list[Gasto]   (ordenada por data)",
            "# _entradas: list[Entrada]   (ordenada por data)",
            "# _parcelamentos: dict[str, Parcelamento]",
            "# _historico: Pilha[Acao]",
        ],
        [
            "+ dia_inicio_ciclo: int  «property»",
            "+ ciclo_da_data(d: date): CicloFinanceiro",
            "+ executar(acao: Acao): Acao",
            "+ desfazer(): Acao | None",
            "+ criar_caixinha(tipo, nome, aporte, icone, **extras): Caixinha",
            "+ remover_caixinha(caixinha_id: str)",
            "+ lancar_gasto(descricao, valor, data, caixinha_id): Gasto",
            "+ remover_gasto(gasto_id: str)",
            "+ lancar_entrada(descricao, valor, data, natureza): Entrada",
            "+ remover_entrada(entrada_id: str)",
            "+ criar_parcelamento(descricao, valor_total, n, venc): Parcelamento",
            "+ remover_parcelamento(parcelamento_id: str)",
            "+ pagar_parcela(parcelamento_id, numero, em: date)",
            "+ gastos_do_ciclo(ciclo, ordem): list[Gasto]",
            "+ entradas_do_ciclo(ciclo): list[Entrada]",
            "+ proximos_vencimentos(quantidade): list[Parcela]",
            "+ resumo(hoje: date, ciclo): Resumo",
            "+ sugerir_caixinha(descricao, classificador): Sugestao | None",
            "+ para_dict(): dict   + de_dict(dados): Casa  «classmethod»",
            "+ __str__(): str   + __repr__(): str",
        ],
        x=470,
        y=80,
    )
    resumo = Classe(
        "Resumo",
        [
            "+ ciclo: CicloFinanceiro",
            "+ renda, extras, gasto_total: Dinheiro",
            "+ alocado, livre, excedente: Dinheiro",
            "+ livre_por_dia, previsto: Dinheiro",
            "+ linhas: list[LinhaCaixinha]",
            "+ pct_do_ciclo, pct_gasto: int",
            "+ situacao: str",
        ],
        ["+ entrou: Dinheiro  «property»", "+ estado: str  «property»"],
        estereotipo="dataclass frozen",
        estilo="valor",
        x=30,
        y=80,
    )
    linha = Classe(
        "LinhaCaixinha",
        [
            "+ caixinha: Caixinha",
            "+ gasto, disponivel: Dinheiro",
            "+ percentual: int",
            "+ estourou: bool",
            "+ dica: str",
        ],
        estereotipo="dataclass frozen",
        estilo="valor",
        x=30,
    )
    linha.y = _abaixo(resumo, 60)
    ciclo = Classe(
        "CicloFinanceiro",
        ["+ inicio: date", "+ fim: date", "+ dia_inicio: int"],
        [
            "+ da_data(d, dia_inicio): CicloFinanceiro  «classmethod»",
            "+ anterior(): CicloFinanceiro",
            "+ proximo(): CicloFinanceiro",
            "+ contem(d: date): bool",
            "+ dia_atual(hoje): int",
            "+ dias_restantes(hoje): int",
            "+ total_dias: int  «property»",
            "+ rotulo: str  «property»",
            "+ __str__(): str",
        ],
        estereotipo="dataclass frozen",
        estilo="valor",
        x=1010,
        y=80,
    )
    dinheiro = Classe(
        "Dinheiro",
        ["+ centavos: int"],
        [
            "+ zero(): Dinheiro  «classmethod»",
            "+ de_reais(reais): Dinheiro  «classmethod»",
            "+ de_texto(texto: str): Dinheiro  «classmethod»",
            "+ __add__, __sub__, __mul__, __neg__",
            "+ __lt__, __eq__ (order=True)  + __bool__",
            "+ __str__(): str   \"R$ 1.234,56\"",
            "+ positivo_ou_zero(): Dinheiro",
            "+ dividir_em(partes: int): list[Dinheiro]",
        ],
        estereotipo="dataclass frozen",
        estilo="valor",
        x=1010,
    )
    dinheiro.y = _abaixo(ciclo, 40)

    y2 = max(_abaixo(casa, 90), _abaixo(linha, 90), _abaixo(dinheiro, 90))
    caixinha = Classe(
        "Caixinha",
        [
            "+ id: str",
            "# _nome: str",
            "# _aporte: Dinheiro | None",
            "+ icone: str",
            "+ tipo: str {classe}",
            "+ nome_do_tipo: str {classe}",
            "# _registro: dict[str, type] {classe}",
        ],
        [
            "+ nome: str  «property» (valida)",
            "+ aporte: Dinheiro | None  «property» (valida)",
            "+ disponivel(gasto): Dinheiro",
            "+ estourou(gasto): bool",
            "+ percentual_usado(gasto): int",
            "+ alocado_da_renda(gasto): Dinheiro",
            "+ entra_no_ritmo(): bool",
            "+ acumula_entre_ciclos(): bool*",
            "+ dica(gasto: Dinheiro): str*",
            "+ criar(tipo, nome, ...): Caixinha  «classmethod»",
            "+ de_dict(dados): Caixinha  «classmethod»",
            "+ para_dict(): dict",
            "+ __str__, __repr__, __eq__, __hash__",
        ],
        estereotipo="abstract",
        estilo="abstrata",
        abstrata=True,
        x=180,
        y=y2,
    )
    lanc = Classe(
        "Lancamento",
        ["+ id: str", "+ descricao: str", "+ valor: Dinheiro", "+ data: date"],
        [
            "+ sinal: int  «property»*",
            "+ efeito_no_saldo(): Dinheiro",
            "+ para_dict(): dict",
            "+ __str__, __repr__, __eq__, __hash__",
            "+ __lt__(outro): bool  (ordem por data)",
        ],
        estereotipo="abstract",
        estilo="abstrata",
        abstrata=True,
        x=640,
        y=y2,
    )
    parc = Classe(
        "Parcelamento",
        [
            "+ id: str",
            "+ descricao: str",
            "+ valor_total: Dinheiro",
            "+ total_parcelas: int",
            "+ primeiro_vencimento: date",
            "# _pagamentos: dict[int, date]",
        ],
        [
            "+ valor_da_parcela(n): Dinheiro",
            "+ vencimento(n): date",
            "+ parcela(n): Parcela",
            "+ cronograma(): list[Parcela]",
            "+ parcelas_em_aberto(): list[Parcela]",
            "+ pagar(n, em: date)",
            "+ estornar(n)",
            "+ total_pago, falta_pagar: Dinheiro  «property»",
            "+ quitado: bool  «property»",
            "+ __len__, __str__, __repr__",
        ],
        x=960,
        y=y2,
    )
    parcela = Classe(
        "Parcela",
        [
            "+ parcelamento_id: str",
            "+ descricao: str",
            "+ numero, total: int",
            "+ valor: Dinheiro",
            "+ vencimento: date",
            "+ pago_em: date | None",
        ],
        ["+ status(hoje): str", "+ __str__(): str"],
        estereotipo="dataclass frozen",
        estilo="valor",
        x=1250,
        y=y2,
    )

    y3 = max(_abaixo(caixinha, 70), _abaixo(lanc, 70))
    fixa = Classe("ContaFixa", ["tipo = \"conta_fixa\""], ["+ acumula_entre_ciclos(): bool", "+ dica(gasto): str"], x=30, y=y3)
    variavel = Classe("Variavel", ["tipo = \"variavel\""], ["+ acumula_entre_ciclos(): bool", "+ dica(gasto): str"], x=0, y=y3)
    variavel.x = _direita(fixa, 25)
    reserva = Classe(
        "Reserva",
        ["tipo = \"reserva\""],
        [
            "+ acumula_entre_ciclos(): bool",
            "+ entra_no_ritmo(): bool",
            "+ alocado_da_renda(gasto): Dinheiro",
            "+ dica(gasto): str",
        ],
        x=0,
        y=y3,
    )
    reserva.x = _direita(variavel, 25)
    objetivo = Classe(
        "Objetivo",
        ["tipo = \"objetivo\"", "# _meta: Dinheiro"],
        [
            "+ meta: Dinheiro  «property» (valida)",
            "+ ciclos_para_meta(): int | None",
            "+ dica(gasto): str   (usa super())",
            "+ para_dict(): dict",
            "+ __str__(): str",
        ],
        x=0,
    )
    gasto = Classe("Gasto", ["+ caixinha_id: str | None"], ["+ sinal: int  (−1)", "+ de_dict(d): Gasto  «classmethod»"], x=600, y=y3)
    entrada = Classe(
        "Entrada",
        ["+ natureza: str", "+ NATUREZAS: dict {classe}"],
        ["+ sinal: int  (+1)", "+ de_dict(d): Entrada  «classmethod»"],
        x=0,
        y=y3,
    )
    entrada.x = _direita(gasto, 40)
    objetivo.y = _abaixo(reserva, 60)
    reserva.medir()
    objetivo.medir()
    objetivo.x = reserva.x + (reserva.largura - objetivo.largura) / 2

    classes = [casa, resumo, linha, ciclo, dinheiro, caixinha, lanc, parc, parcela, fixa, variavel, reserva, objetivo, gasto, entrada]
    for c in classes:
        c.medir()
    casa.medir()
    bus_caix = y3 - 30
    bus_lanc = y3 - 30
    ligs = [
        Ligacao("Casa", "Caixinha", "composicao", "bottom", "top", 0.15, 0.6, meio=y2 - 45, mult_o="1", mult_d="0..*"),
        Ligacao("Casa", "Lancamento", "composicao", "bottom", "top", 0.55, 0.5, meio=y2 - 30, mult_o="1", mult_d="0..*", rotulo="_gastos / _entradas"),
        Ligacao("Casa", "Parcelamento", "composicao", "bottom", "top", 0.9, 0.4, meio=y2 - 45, mult_o="1", mult_d="0..*"),
        Ligacao("Casa", "Resumo", "dependencia", "left", "right", 0.12, 0.3, rotulo="«cria»"),
        Ligacao("Casa", "CicloFinanceiro", "dependencia", "right", "left", 0.08, 0.2, rotulo="«usa»"),
        Ligacao("Resumo", "LinhaCaixinha", "composicao", "bottom", "top", 0.4, 0.4, mult_o="1", mult_d="0..*"),
        Ligacao("Resumo", "CicloFinanceiro", "associacao", "top", "top", 0.8, 0.5, via=[(0, 0)], mult_d="1"),
        Ligacao("LinhaCaixinha", "Caixinha", "agregacao", "bottom", "top", 0.5, 0.2, meio=y2 - 60, mult_o="0..*", mult_d="1"),
        Ligacao("Parcelamento", "Parcela", "dependencia", "right", "left", 0.3, 0.3, rotulo="«cria»", mult_d="1..*"),
        Ligacao("Gasto", "Caixinha", "associacao", "left", "right", 0.5, 0.75, mult_o="0..*", mult_d="0..1", rotulo="caixinha_id"),
        Ligacao("ContaFixa", "Caixinha", "heranca", "top", "bottom", 0.5, 0.5, meio=bus_caix),
        Ligacao("Variavel", "Caixinha", "heranca", "top", "bottom", 0.5, 0.5, meio=bus_caix),
        Ligacao("Reserva", "Caixinha", "heranca", "top", "bottom", 0.5, 0.5, meio=bus_caix),
        Ligacao("Objetivo", "Reserva", "heranca", "top", "bottom"),
        Ligacao("Gasto", "Lancamento", "heranca", "top", "bottom", 0.5, 0.5, meio=bus_lanc),
        Ligacao("Entrada", "Lancamento", "heranca", "top", "bottom", 0.5, 0.5, meio=bus_lanc),
    ]
    # Resumo -> Ciclo passa por cima de tudo
    r_top = resumo.porta("top", 0.8)
    c_top = ciclo.porta("top", 0.5)
    ligs[6].via = [(r_top[0], 66), (c_top[0], 66)]
    # Gasto -> Caixinha: entra pela direita da Caixinha
    gasto_l = gasto.porta("left", 0.5)
    caix_r = caixinha.porta("right", 0.75)
    ligs[9].via = [((gasto_l[0] + caix_r[0]) / 2 + 20, gasto_l[1])]
    ligs[9].via.append((ligs[9].via[0][0], caix_r[1]))

    altura = max(_abaixo(objetivo, 40), _abaixo(entrada, 40), _abaixo(parcela, 40), _abaixo(parc, 40)) + 30
    notas = [
        Nota(
            [
                "Dinheiro, date e CicloFinanceiro aparecem como tipos de atributos;",
                "as setas para eles foram omitidas para não poluir o diagrama.",
                "Polimorfismo: Casa.resumo() chama alocado_da_renda(), dica() e",
                "acumula_entre_ciclos() numa coleção com os 4 tipos de caixinha.",
            ],
            x=960,
            y=_abaixo(parc, 30),
        )
    ]
    return Diagrama(
        "Diagrama de classes — versão final (1/3): domínio",
        "Pacote app/modelos — Finança da Casa · Programação Orientada a Objetos",
        1430,
        max(altura, _abaixo(parc, 110)),
        classes,
        ligs,
        notas,
    )


# ============================================================================
# FINAL — folha 2: ações (Command) e estruturas de dados
# ============================================================================


def final_acoes() -> Diagrama:
    casa = Classe(
        "Casa",
        ["# _historico: Pilha[Acao]", "…"],
        [
            "+ executar(acao: Acao): Acao",
            "+ desfazer(): Acao | None",
            "+ tamanho_historico: int  «property»",
            "+ pode_desfazer: bool  «property»",
            "# _inserir_gasto(g) / _retirar_gasto(id)",
            "# _inserir_entrada(e) / _retirar_entrada(id)",
            "# _inserir_caixinha(c) / _retirar_caixinha(id)",
            "# _inserir_parcelamento(p) / _retirar_parcelamento(id)",
            "…",
        ],
        x=40,
        y=80,
    )
    acao = Classe(
        "Acao",
        [],
        ["+ executar(casa: Casa)*", "+ desfazer(casa: Casa)*", "+ descricao: str  «property»*"],
        estereotipo="interface",
        estilo="interface",
        abstrata=True,
        x=640,
        y=80,
    )
    pilha = Classe(
        "Pilha[T]",
        ["# _topo: _No[T] | None", "# _tamanho: int"],
        [
            "+ empilhar(valor: T)   O(1)",
            "+ desempilhar(): T   O(1)",
            "+ topo(): T   O(1)",
            "+ esta_vazia(): bool",
            "+ __len__(): int",
            "+ __iter__(): Iterator[T]",
            "+ __repr__(): str",
        ],
        estereotipo="estrutura de dados",
        estilo="estrutura",
        x=40,
    )
    no = Classe("_No[T]", ["+ valor: T", "+ proximo: _No[T] | None"], estilo="estrutura", x=40)
    fila = Classe(
        "FilaDePrioridade[T]",
        ["# _dados: list[tuple[chave, ordem, T]]", "# _chave: Callable[[T], Any]", "# _contador: int"],
        [
            "+ inserir(item: T)   O(log n)",
            "+ remover_minimo(): T   O(log n)",
            "+ ver_minimo(): T   O(1)",
            "+ esta_vazia(): bool",
            "+ __len__(): int",
            "# _subir(i)  # _descer(i)",
            "# _menor(i, j)  # _trocar(i, j)",
        ],
        estereotipo="estrutura de dados (heap)",
        estilo="estrutura",
        x=0,
    )
    algoritmos = Classe(
        "estruturas.ordenacao / estruturas.busca",
        [],
        [
            "+ merge_sort(itens, chave, decrescente): list   O(n log n)",
            "+ limite_inferior(itens, alvo, chave): int   O(log n)",
            "+ limite_superior(itens, alvo, chave): int   O(log n)",
            "+ fatia_por_intervalo(itens, ini, fim, chave): list",
            "+ inserir_ordenado(itens, item, chave): int",
        ],
        estereotipo="módulo (funções)",
        estilo="estrutura",
        x=0,
    )
    casa.medir()
    pilha.y = _abaixo(casa, 70)
    no.y = _abaixo(pilha, 60)
    pilha.medir()
    fila.x = _direita(pilha, 60)
    fila.y = pilha.y
    algoritmos.x = fila.x
    algoritmos.y = _abaixo(fila, 50)

    nomes = [
        ("AdicionarGasto", ["+ gasto: Gasto"]),
        ("RemoverGasto", ["+ gasto_id: str", "+ gasto: Gasto | None"]),
        ("AdicionarEntrada", ["+ entrada: Entrada"]),
        ("RemoverEntrada", ["+ entrada_id: str", "+ entrada: Entrada | None"]),
        ("AdicionarCaixinha", ["+ caixinha: Caixinha"]),
        ("RemoverCaixinha", ["+ caixinha_id: str", "+ caixinha: Caixinha | None"]),
        ("AdicionarParcelamento", ["+ parcelamento: Parcelamento"]),
        ("RemoverParcelamento", ["+ parcelamento_id: str", "+ parcelamento: … | None"]),
        ("PagarParcela", ["+ parcelamento_id: str", "+ numero: int", "+ em: date", "# _nome: str"]),
    ]
    metodos = ["+ executar(casa)", "+ desfazer(casa)", "+ descricao: str"]
    concretas = []
    x0, y0 = 560, _abaixo(acao, 90)
    for i, (nome, attrs) in enumerate(nomes):
        c = Classe(nome, attrs, metodos, x=0, y=0, largura=150)
        c.medir()
        col, lin = i % 3, i // 3
        c.x = x0 + col * 180
        c.y = y0 + lin * 120
        concretas.append(c)
    acao.medir()
    acao.x = x0 + 180 + (150 - acao.largura) / 2 + (concretas[1].largura - 150) / 2

    classes = [casa, acao, pilha, no, fila, algoritmos, *concretas]
    ligs = [
        Ligacao("Casa", "Pilha[T]", "composicao", "bottom", "top", 0.3, 0.3, mult_o="1", mult_d="1", rotulo="_historico"),
        Ligacao("Pilha[T]", "_No[T]", "composicao", "bottom", "top", 0.3, 0.3, mult_o="1", mult_d="0..*"),
        Ligacao("Pilha[T]", "Acao", "agregacao", "right", "left", 0.2, 0.5, mult_o="1", mult_d="0..*", rotulo="T = Acao", via=[]),
        Ligacao("Casa", "Acao", "dependencia", "right", "left", 0.15, 0.25, rotulo="executar / desfazer"),
        Ligacao("Casa", "FilaDePrioridade[T]", "dependencia", "right", "top", 0.85, 0.5, rotulo="«usa» proximos_vencimentos"),
        Ligacao("Casa", "estruturas.ordenacao / estruturas.busca", "dependencia", "bottom", "right", 0.85, 0.5),
    ]
    # Pilha -> Acao: sobe pela lateral direita
    fila.medir()
    pt = pilha.porta("top", 0.85)
    al = acao.porta("left", 0.75)
    xv = fila.x + fila.largura + 45
    ligs[2].lado_o, ligs[2].frac_o = "top", 0.85
    ligs[2].lado_d, ligs[2].frac_d = "left", 0.75
    ligs[2].via = [(pt[0], pilha.y - 40), (xv, pilha.y - 40), (xv, al[1])]
    # Casa -> módulo: desce pela direita até o módulo
    cb = casa.porta("bottom", 0.85)
    ar = algoritmos.porta("right", 0.5)
    ligs[5].lado_o, ligs[5].frac_o = "right", 0.92
    cr = casa.porta("right", 0.92)
    algoritmos.medir()
    xd = algoritmos.x + algoritmos.largura + 25
    ligs[5].via = [(xd, cr[1]), (xd, ar[1])]
    ligs[5].rotulo = "«usa» gastos_do_ciclo"
    bus = y0 - 35
    for c in concretas[:3]:
        ligs.append(Ligacao(c.nome, "Acao", "realizacao", "top", "bottom", 0.5, 0.5, meio=bus))
    for i, c in enumerate(concretas[3:]):
        # linhas de baixo sobem pela lateral esquerda da coluna
        topo = c.porta("top", 0.5)
        ligs.append(Ligacao(c.nome, "Acao", "realizacao", "top", "bottom", 0.5, 0.5, via=[(topo[0], c.y - 22), (topo[0] + 82 if (i % 3) < 2 else topo[0] - 98, c.y - 22), (topo[0] + 82 if (i % 3) < 2 else topo[0] - 98, bus)]))
    altura = max(_abaixo(concretas[-1], 50), _abaixo(no, 50), _abaixo(algoritmos, 50))
    notas = [
        Nota(
            [
                "Padrão Command: cada operação é um objeto com executar() e desfazer().",
                "Casa.desfazer() desempilha a última Acao e chama desfazer() sem saber",
                "o tipo concreto (polimorfismo sobre 9 implementações).",
            ],
            x=x0,
            y=altura - 10,
        )
    ]
    return Diagrama(
        "Diagrama de classes — versão final (2/3): ações e estruturas de dados",
        "Pacotes app/modelos/acoes.py e app/estruturas — padrão Command, pilha encadeada, heap, merge sort e busca binária",
        1180,
        altura + 50,
        classes,
        ligs,
        notas,
    )


# ============================================================================
# FINAL — folha 3: serviços, IA, persistência e exceções
# ============================================================================


def final_servicos() -> Diagrama:
    estado = Classe(
        "Estado",
        [
            "# _repositorio: Repositorio",
            "# _trava: threading.Lock",
            "+ casa: Casa",
            "+ hoje: Callable[[], date]",
            "+ classificador: Classificador",
            "+ gravador: GravadorEmSegundoPlano",
            "+ aviso_ao_iniciar: str | None",
        ],
        [
            "+ alterar(operacao: Callable[[Casa], T]): T",
            "+ aguardar_gravacao()",
            "+ encerrar()",
            "+ ciclo(chave: str | None): CicloFinanceiro",
        ],
        estilo="servico",
        x=470,
        y=80,
    )
    transacao = Classe(
        "Transacao",
        ["# _casa: Casa", "# _trava: threading.Lock", "# _historico_no_inicio: int", "+ confirmada: bool"],
        ["+ __enter__(): Casa", "+ __exit__(tipo, erro, rastro): bool", "+ __repr__(): str"],
        estereotipo="gerenciador de contexto",
        estilo="servico",
        x=40,
        y=80,
    )
    gravador = Classe(
        "GravadorEmSegundoPlano",
        [
            "# _repositorio: Repositorio",
            "# _casa: Callable[[], Casa]",
            "# _trava: threading.Lock",
            "# _fila: queue.Queue",
            "# _thread: threading.Thread",
            "+ gravacoes: int",
            "+ ultimo_erro: ErroFinanca | None",
        ],
        [
            "+ agendar()            (produtor)",
            "+ aguardar()           (Queue.join)",
            "+ encerrar()           (sinal + Thread.join)",
            "# _trabalhar()         (consumidor, na thread)",
            "# _gravar()",
            "+ __enter__(), __exit__()",
        ],
        estereotipo="gerenciador de contexto · thread",
        estilo="servico",
        x=900,
        y=80,
    )
    casa = Classe("Casa", [], ["+ sugerir_caixinha(descricao, classificador)", "+ exemplos_de_treino(): list[tuple]", "…"], x=40)
    transacao.medir()
    casa.y = _abaixo(transacao, 60)

    y2 = max(_abaixo(estado, 90), _abaixo(gravador, 90), _abaixo(casa, 90))
    repo = Classe(
        "Repositorio",
        [],
        ["+ carregar(): Casa*", "+ salvar(casa: Casa)*"],
        estereotipo="interface",
        estilo="interface",
        abstrata=True,
        x=860,
        y=y2,
    )
    classif = Classe(
        "Classificador",
        [],
        ["+ treinar(exemplos: list[tuple[str, str]])*", "+ prever(texto: str): Sugestao | None*"],
        estereotipo="interface",
        estilo="interface",
        abstrata=True,
        x=330,
        y=y2,
    )
    sugestao = Classe(
        "Sugestao",
        ["+ rotulo: str", "+ confianca: float"],
        ["+ __str__(): str"],
        estereotipo="dataclass frozen",
        estilo="valor",
        x=40,
        y=y2,
    )
    y3 = max(_abaixo(repo, 70), _abaixo(classif, 70))
    knn = Classe(
        "ClassificadorKNN",
        ["# _k: int", "# _exemplos: list[tuple[set[str], str]]"],
        ["+ similaridade(a, b): float  «staticmethod»", "+ treinar(exemplos)", "+ prever(texto): Sugestao | None", "+ __repr__(): str"],
        estilo="dominio",
        x=180,
        y=y3,
    )
    nb = Classe(
        "ClassificadorNaiveBayes",
        ["# _docs_por_rotulo: Counter[str]", "# _palavras_por_rotulo: dict[str, Counter]", "# _vocabulario: set[str]"],
        ["+ treinar(exemplos)", "+ prever(texto): Sugestao | None", "# _limpar()", "+ __repr__(): str"],
        estilo="dominio",
        x=0,
        y=y3,
    )
    nb.x = _direita(knn, 40)
    rjson = Classe(
        "RepositorioJson",
        ["+ caminho: Path"],
        ["+ carregar(): Casa", "+ salvar(casa: Casa)", "# _guardar_copia_do_corrompido(): Path", "+ __repr__(): str"],
        estilo="dominio",
        x=0,
        y=y3,
    )
    rjson.x = _direita(nb, 70)
    rmem = Classe(
        "RepositorioEmMemoria",
        ["# _dados: dict"],
        ["+ carregar(): Casa", "+ salvar(casa: Casa)", "+ __repr__(): str"],
        estilo="dominio",
        x=0,
        y=y3,
    )
    rmem.x = _direita(rjson, 40)
    repo.medir()
    rjson.medir()
    rmem.medir()
    repo.x = (rjson.x + rmem.x + rmem.largura) / 2 - repo.largura / 2
    classif.medir()
    nb.medir()
    classif.x = (knn.x + nb.x + nb.largura) / 2 - classif.largura / 2

    # exceções
    y4 = max(_abaixo(knn, 80), _abaixo(nb, 80), _abaixo(rjson, 80))
    exc = Classe("Exception", [], [], estereotipo="Python", estilo="externa", x=640, y=y4)
    raiz = Classe("ErroFinanca", [], [], estilo="erro", x=620, y=0)
    raiz.y = _abaixo(exc, 40)
    negocio = Classe("ErroDeNegocio", [], [], estilo="erro", x=480, y=0)
    persist = Classe("ErroDePersistencia", [], [], estilo="erro", x=760, y=0)
    negocio.y = persist.y = _abaixo(raiz, 40)
    nao = Classe("NaoEncontrado", [], [], estilo="erro", x=490, y=0)
    nao.y = _abaixo(negocio, 40)
    for c in (exc, raiz, negocio, persist, nao):
        c.medir()
    exc.x = raiz.x + (raiz.largura - exc.largura) / 2
    nao.x = negocio.x + (negocio.largura - nao.largura) / 2

    classes = [estado, transacao, gravador, casa, repo, classif, sugestao, knn, nb, rjson, rmem, exc, raiz, negocio, persist, nao]
    for c in classes:
        c.medir()
    ligs = [
        Ligacao("Estado", "Transacao", "dependencia", "left", "right", 0.35, 0.4, rotulo="«cria» em alterar()"),
        Ligacao("Estado", "GravadorEmSegundoPlano", "composicao", "right", "left", 0.35, 0.35, mult_o="1", mult_d="1"),
        Ligacao("Estado", "Casa", "associacao", "left", "right", 0.75, 0.5, mult_d="1", rotulo="casa"),
        Ligacao("Transacao", "Casa", "associacao", "bottom", "top", 0.5, 0.5, mult_d="1"),
        Ligacao("Estado", "Repositorio", "agregacao", "bottom", "top", 0.75, 0.3, meio=y2 - 40, mult_o="1", mult_d="1"),
        Ligacao("Estado", "Classificador", "agregacao", "bottom", "top", 0.25, 0.6, meio=y2 - 40, mult_o="1", mult_d="1"),
        Ligacao("GravadorEmSegundoPlano", "Repositorio", "associacao", "bottom", "top", 0.5, 0.75, meio=y2 - 25, mult_d="1", rotulo="salvar() na thread"),
        Ligacao("Classificador", "Sugestao", "dependencia", "left", "right", 0.5, 0.5, rotulo="«cria»"),
        Ligacao("Casa", "Classificador", "dependencia", "bottom", "top", 0.5, 0.2, meio=y2 - 25, rotulo="«usa»"),
        Ligacao("ClassificadorKNN", "Classificador", "realizacao", "top", "bottom", meio=y3 - 30),
        Ligacao("ClassificadorNaiveBayes", "Classificador", "realizacao", "top", "bottom", meio=y3 - 30),
        Ligacao("RepositorioJson", "Repositorio", "realizacao", "top", "bottom", meio=y3 - 30),
        Ligacao("RepositorioEmMemoria", "Repositorio", "realizacao", "top", "bottom", meio=y3 - 30),
        Ligacao("ErroFinanca", "Exception", "heranca", "top", "bottom"),
        Ligacao("ErroDeNegocio", "ErroFinanca", "heranca", "top", "bottom", meio=negocio.y - 20),
        Ligacao("ErroDePersistencia", "ErroFinanca", "heranca", "top", "bottom", meio=negocio.y - 20),
        Ligacao("NaoEncontrado", "ErroDeNegocio", "heranca", "top", "bottom"),
        Ligacao("RepositorioJson", "ErroDePersistencia", "dependencia", "bottom", "top", 0.92, 0.6, meio=exc.y - 25, rotulo="«lança»"),
    ]
    altura = _abaixo(nao, 60)
    notas = [
        Nota(
            [
                "Threads: as requisições (várias threads do servidor) chamam Estado.alterar();",
                "Transacao segura o Lock durante a alteração e desfaz tudo se houver erro.",
                "O Gravador é um consumidor: tira pedidos da Queue e grava com o mesmo Lock.",
                "encerrar() coloca um sinal de parada na fila e faz join() na thread.",
            ],
            x=40,
            y=y4,
        ),
        Nota(
            [
                "IA: KNN (similaridade de Jaccard, voto ponderado)",
                "e Naive Bayes multinomial (suavização de Laplace)",
                "implementam a mesma interface Classificador e são",
                "comparados por avaliar() (deixa-um-de-fora).",
            ],
            x=930,
            y=y4 + 40,
        ),
    ]
    return Diagrama(
        "Diagrama de classes — versão final (3/3): serviços, IA, persistência e exceções",
        "Pacotes app/estado.py, app/servicos, app/ia, app/repositorio.py e app/modelos/erros.py",
        1280,
        altura,
        classes,
        ligs,
        notas,
    )


# ============================================================================
# INICIAL — primeira versão do código (commit e830d1a)
# ============================================================================


def inicial() -> Diagrama:
    casa = Classe(
        "Casa",
        [
            "+ nome: str",
            "# _dia_inicio_ciclo: int",
            "# _caixinhas: dict[str, Caixinha]",
            "# _gastos: list[Gasto]",
            "# _entradas: list[Entrada]",
            "# _parcelamentos: dict[str, Parcelamento]",
            "# _historico: Pilha[Acao]",
        ],
        [
            "+ executar(acao) / desfazer()",
            "+ criar_caixinha / remover_caixinha",
            "+ lancar_gasto / remover_gasto",
            "+ lancar_entrada / remover_entrada",
            "+ criar_parcelamento / pagar_parcela",
            "+ gastos_do_ciclo(ciclo, ordem)",
            "+ proximos_vencimentos(n)",
            "+ resumo(hoje, ciclo): Resumo",
            "+ para_dict() / de_dict()",
        ],
        x=430,
        y=80,
    )
    estado = Classe(
        "Estado",
        ["# _repositorio: Repositorio", "# _trava: threading.Lock", "+ casa: Casa"],
        ["+ alterar(operacao)  (trava + salva)", "+ ciclo(chave)"],
        estilo="servico",
        x=40,
        y=80,
    )
    repo = Classe("Repositorio", [], ["+ carregar(): Casa*", "+ salvar(casa)*"], estereotipo="abstract", estilo="abstrata", abstrata=True, x=40)
    repo.y = _abaixo(estado, 50)
    rjson = Classe("RepositorioJson", ["+ caminho: Path"], ["+ carregar()", "+ salvar(casa)"], x=20)
    rmem = Classe("RepositorioEmMemoria", ["# _dados: dict"], ["+ carregar()", "+ salvar(casa)"], x=0)
    rjson.y = rmem.y = _abaixo(repo, 60)
    rmem.x = _direita(rjson, 20)
    resumo = Classe("Resumo", ["+ ciclo, renda, livre, …", "+ linhas: list[LinhaCaixinha]"], ["+ entrou  «property»"], estereotipo="dataclass", estilo="valor", x=0, y=80)
    casa.medir()
    resumo.x = _direita(casa, 60)
    linha = Classe("LinhaCaixinha", ["+ caixinha: Caixinha", "+ gasto, disponivel: Dinheiro"], estereotipo="dataclass", estilo="valor", x=resumo.x)
    linha.y = _abaixo(resumo, 50)
    dinheiro = Classe("Dinheiro", ["+ centavos: int"], ["+ de_reais / de_texto  «classmethod»", "+ __add__, __sub__, __mul__, __str__"], estereotipo="dataclass frozen", estilo="valor", x=0, y=80)
    resumo.medir()
    dinheiro.x = _direita(resumo, 50)
    ciclo = Classe("CicloFinanceiro", ["+ inicio, fim: date"], ["+ da_data(d, dia)  «classmethod»", "+ anterior() / proximo()"], estereotipo="dataclass frozen", estilo="valor", x=dinheiro.x)
    ciclo.y = _abaixo(dinheiro, 40)

    y2 = max(_abaixo(casa, 80), _abaixo(rjson, 80), _abaixo(linha, 80), _abaixo(ciclo, 80))
    caixinha = Classe(
        "Caixinha",
        ["+ id: str", "# _nome: str", "# _aporte: Dinheiro | None"],
        ["+ nome / aporte  «property»", "+ alocado_da_renda(gasto)", "+ acumula_entre_ciclos()*", "+ dica(gasto)*", "+ __repr__()"],
        estereotipo="abstract",
        estilo="abstrata",
        abstrata=True,
        x=160,
        y=y2,
    )
    lanc = Classe("Lancamento", ["+ id, descricao, valor, data"], ["+ sinal  «property»*", "+ efeito_no_saldo()", "+ __repr__()"], estereotipo="abstract", estilo="abstrata", abstrata=True, x=560, y=y2)
    parc = Classe("Parcelamento", ["+ descricao, valor_total", "+ total_parcelas: int", "# _pagamentos: dict"], ["+ cronograma(): list[Parcela]", "+ pagar(n, em) / estornar(n)"], x=820, y=y2)
    parcela = Classe("Parcela", ["+ numero, valor, vencimento"], ["+ status(hoje)"], estereotipo="dataclass frozen", estilo="valor", x=0, y=y2)
    parc.medir()
    parcela.x = _direita(parc, 60)
    y3 = _abaixo(caixinha, 60)
    fixa = Classe("ContaFixa", [], ["+ acumula_entre_ciclos()", "+ dica(gasto)"], x=30, y=y3)
    var = Classe("Variavel", [], ["+ acumula_entre_ciclos()", "+ dica(gasto)"], x=0, y=y3)
    var.x = _direita(fixa, 20)
    res = Classe("Reserva", [], ["+ acumula_entre_ciclos()", "+ alocado_da_renda(gasto)", "+ dica(gasto)"], x=0, y=y3)
    res.x = _direita(var, 20)
    gasto = Classe("Gasto", ["+ caixinha_id"], ["+ sinal (−1)"], x=520, y=y3)
    entrada = Classe("Entrada", ["+ natureza"], ["+ sinal (+1)"], x=0, y=y3)
    entrada.x = _direita(gasto, 30)
    acao = Classe("Acao", [], ["+ executar(casa)*", "+ desfazer(casa)*"], estereotipo="abstract", estilo="abstrata", abstrata=True, x=830, y=y3)
    cmds = Classe("AdicionarGasto, RemoverGasto, … (8 ações)", [], ["+ executar(casa)", "+ desfazer(casa)"], x=800)
    cmds.y = _abaixo(acao, 50)
    pilha = Classe("Pilha[T]", ["# _topo: _No[T]"], ["+ empilhar / desempilhar"], estilo="estrutura", x=0, y=y3)
    acao.medir()
    pilha.x = _direita(acao, 120)
    fila = Classe("FilaDePrioridade[T]", ["# _dados: list"], ["+ inserir / remover_minimo"], estilo="estrutura", x=pilha.x)
    fila.y = _abaixo(pilha, 40)
    erro = Classe("ErroDeNegocio", [], [], estilo="erro", x=40)
    nao = Classe("NaoEncontrado", [], [], estilo="erro", x=40)
    erro.y = _abaixo(fixa, 60)
    nao.y = _abaixo(erro, 35)

    classes = [casa, estado, repo, rjson, rmem, resumo, linha, dinheiro, ciclo, caixinha, lanc, parc, parcela, fixa, var, res, gasto, entrada, acao, cmds, pilha, fila, erro, nao]
    for c in classes:
        c.medir()
    b1 = y3 - 25
    ligs = [
        Ligacao("Estado", "Casa", "associacao", "right", "left", 0.5, 0.2, mult_d="1"),
        Ligacao("Estado", "Repositorio", "agregacao", "bottom", "top", mult_d="1"),
        Ligacao("RepositorioJson", "Repositorio", "heranca", "top", "bottom", meio=rjson.y - 25),
        Ligacao("RepositorioEmMemoria", "Repositorio", "heranca", "top", "bottom", meio=rjson.y - 25),
        Ligacao("Casa", "Resumo", "dependencia", "right", "left", 0.15, 0.4, rotulo="«cria»"),
        Ligacao("Resumo", "LinhaCaixinha", "composicao", "bottom", "top", mult_d="0..*"),
        Ligacao("Casa", "Caixinha", "composicao", "bottom", "top", 0.15, 0.6, meio=y2 - 40, mult_d="0..*"),
        Ligacao("Casa", "Lancamento", "composicao", "bottom", "top", 0.6, 0.5, meio=y2 - 30, mult_d="0..*"),
        Ligacao("Casa", "Parcelamento", "composicao", "bottom", "top", 0.9, 0.4, meio=y2 - 40, mult_d="0..*"),
        Ligacao("Parcelamento", "Parcela", "dependencia", "right", "left", rotulo="«cria»"),
        Ligacao("ContaFixa", "Caixinha", "heranca", "top", "bottom", meio=b1),
        Ligacao("Variavel", "Caixinha", "heranca", "top", "bottom", meio=b1),
        Ligacao("Reserva", "Caixinha", "heranca", "top", "bottom", meio=b1),
        Ligacao("Gasto", "Lancamento", "heranca", "top", "bottom", meio=b1),
        Ligacao("Entrada", "Lancamento", "heranca", "top", "bottom", meio=b1),
        Ligacao("AdicionarGasto, RemoverGasto, … (8 ações)", "Acao", "heranca", "top", "bottom"),
        Ligacao("Pilha[T]", "Acao", "agregacao", "left", "right", mult_d="0..*"),
        Ligacao("NaoEncontrado", "ErroDeNegocio", "heranca", "top", "bottom"),
    ]
    altura = max(_abaixo(cmds, 50), _abaixo(nao, 50), _abaixo(fila, 50)) + 10
    return Diagrama(
        "Diagrama de classes — versão inicial",
        "Modelo da primeira versão do código (commit e830d1a, 24/11/2026). Membros resumidos; ver versão final para o detalhe.",
        1250,
        altura,
        classes,
        ligs,
    )


def main() -> None:
    gerados = exportar([("diagrama-classes-inicial", inicial())], PASTA, "uml-inicial.pdf")
    gerados += exportar(
        [
            ("diagrama-classes-final-1-dominio", final_dominio()),
            ("diagrama-classes-final-2-acoes-estruturas", final_acoes()),
            ("diagrama-classes-final-3-servicos-ia", final_servicos()),
        ],
        PASTA,
        "uml-final.pdf",
    )
    for g in gerados:
        print(g.relative_to(RAIZ))


if __name__ == "__main__":
    main()
