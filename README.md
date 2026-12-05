# Finança da Casa

Controle financeiro para casas compartilhadas, feito em **Python**. Com ele dá
para organizar o dinheiro do mês em **caixinhas** (Aluguel, Mercado, Reserva…),
lançar **gastos** e **entradas**, acompanhar **parcelamentos** e ver quanto do
dinheiro ainda está **livre** no ciclo e se os gastos estão no ritmo.

Uma **IA própria** (KNN e Naive Bayes, sem bibliotecas de ML) aprende com os
gastos já lançados e sugere a caixinha de cada gasto novo pela descrição.

Tecnologias: Python 3.11+, FastAPI (servidor web e API), Jinja2 (páginas HTML)
e pytest (testes). Os dados ficam num arquivo JSON.

**Trabalho Final de Programação Orientada a Objetos** — Bacharelado em
Inteligência Artificial, UFCAT · Prof. Dr. Márcio de Souza Dias.

**Equipe:** Vinícius Borelli · Arthur Lopes · Mauricio Nimer

| Entregável | Arquivo |
|---|---|
| Relatório técnico | [`docs/relatorio-tecnico.pdf`](docs/relatorio-tecnico.pdf) |
| UML inicial | [`docs/uml/uml-inicial.pdf`](docs/uml/uml-inicial.pdf) |
| UML final (3 folhas) | [`docs/uml/uml-final.pdf`](docs/uml/uml-final.pdf) |
| Código e testes | `app/`, `tests/`, `main.py` |

## Telas

<p align="center">
  <img src="prints/01-resumo.png" width="240" alt="Resumo do ciclo com o anel do dinheiro">
  <img src="prints/02-gastos.png" width="240" alt="Lista de gastos do ciclo">
  <img src="prints/05-caixinhas.png" width="240" alt="Caixinhas agrupadas por tipo">
</p>
<p align="center">
  <img src="prints/04-entradas.png" width="240" alt="Entradas do ciclo">
  <img src="prints/06-parcelas.png" width="240" alt="Parcelas e próximos vencimentos">
  <img src="prints/03-gastos-por-maior-valor.png" width="240" alt="Gastos ordenados por maior valor">
</p>

Todas as telas usam dados fictícios (dados de exemplo).

## Como rodar

```bash
# 1. Criar e ativar o ambiente virtual
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS

# 2. Instalar as dependências
pip install -r requirements-dev.txt

# 3. Rodar (um único comando)
python main.py
```

O `main.py` sobe o servidor e abre <http://127.0.0.1:8000> no navegador. Na
primeira execução ele grava os **dados de exemplo**, então já dá para
demonstrar tudo. Opções: `--exemplo` recria os dados de exemplo, `--porta N`
troca a porta, `--sem-navegador` não abre o navegador. O nível do log é
configurável pela variável `FINANCA_LOG` (`DEBUG`, `INFO`, `WARNING`).

A documentação interativa da API fica em <http://127.0.0.1:8000/docs>.

Para rodar os testes:

```bash
pytest
```

## Funcionalidades

| Tela | O que faz |
|---|---|
| **Resumo** | Anel do dinheiro do ciclo (gasto, nas caixinhas, guardado e livre), quanto dá para gastar por dia e ritmo de gasto. |
| **Gastos** | Lança, exclui e ordena gastos (data, valor ou descrição). Navega entre ciclos. A opção **✨ Escolher com IA** escolhe a caixinha pela descrição. |
| **Entradas** | Registra renda e entradas extras do ciclo. |
| **Caixinhas** | Cria caixinhas de quatro tipos: conta fixa, variável, reserva e objetivo (reserva com meta). |
| **Parcelas** | Cadastra e exclui compras parceladas, mostra o cronograma e marca parcelas como pagas. |
| **Desfazer** | Botão no topo que desfaz a última ação, quantas vezes for preciso. |

**Ciclo financeiro:** o "mês" pode começar em qualquer dia (por exemplo, no dia
do salário). Com início no dia 20, o ciclo vai do dia 20 ao dia 19 do mês
seguinte.

## Estrutura do projeto

```
main.py                  Ponto de entrada: python main.py
app/
├── ia/                  Componente de IA
│   └── classificador.py   Interface Classificador → KNN e Naive Bayes; avaliar()
├── servicos/            Concorrência e gerenciadores de contexto
│   ├── transacao.py       Transacao: with + Lock, desfaz tudo se der erro
│   └── gravador.py        Thread que grava em segundo plano (Queue + Lock)
├── estruturas/          Estruturas de dados implementadas do zero
│   ├── pilha.py           Pilha com nós encadeados (histórico do Desfazer)
│   ├── fila_prioridade.py Heap binário mínimo (próximos vencimentos)
│   ├── ordenacao.py       Merge sort (ordenar gastos)
│   └── busca.py           Busca binária (gastos de um ciclo)
├── modelos/             Classes do domínio
│   ├── dinheiro.py        Valor monetário em centavos, com operadores
│   ├── ciclo.py           Ciclo financeiro
│   ├── caixinha.py        Caixinha (abstrata) → ContaFixa, Variavel, Reserva → Objetivo
│   ├── lancamento.py      Lancamento (abstrata) → Gasto, Entrada
│   ├── parcelamento.py    Parcelamento e Parcela
│   ├── acoes.py           Ações que podem ser desfeitas (padrão Command)
│   ├── casa.py            Casa: reúne tudo e calcula o resumo
│   └── erros.py           ErroFinanca → ErroDeNegocio → NaoEncontrado; ErroDePersistencia
├── repositorio.py       Persistência: Repositorio (interface) → JSON / memória
├── estado.py            Casa em memória + trava + gravador + classificador
├── api.py               Rotas da API JSON
├── paginas.py           Rotas das páginas HTML
├── main.py              Montagem da aplicação FastAPI
├── exemplo.py           Dados de exemplo
├── templates/           HTML (Jinja2)
└── static/              CSS, logo e ícone
tests/                   Testes automatizados (pytest)
docs/                    Relatório técnico, UML (inicial e final) e scripts que os geram
prints/                  Capturas de tela
```

## Conceitos aplicados

### Programação Orientada a Objetos

A tabela completa, com arquivo e linha de cada item, está no
[relatório técnico](docs/relatorio-tecnico.pdf) (Seção 3).

| Conceito | Onde |
|---|---|
| Classes e objetos | 15 classes de domínio em `app/modelos/` |
| Encapsulamento | `Caixinha.nome`, `Caixinha.aporte`, `Objetivo.meta` e `Casa.dia_inicio_ciclo` validados por `@property`; atributos internos (`_gastos`, `_historico`, `_pagamentos`) |
| Métodos especiais | `__str__`/`__repr__` nas entidades; `__eq__`/`__hash__` (Caixinha, Lancamento); `__lt__` (ordem de Lancamento); `__len__` (Parcelamento, Pilha); operadores de `Dinheiro` |
| Herança (2+ níveis, `super()`) | `Caixinha` → `Reserva` → `Objetivo`; `Caixinha` → `ContaFixa`, `Variavel`; `Lancamento` → `Gasto`, `Entrada`; `Exception` → `ErroFinanca` → `ErroDeNegocio` → `NaoEncontrado` |
| Polimorfismo | `Casa.resumo()` percorre caixinhas de tipos diferentes chamando `alocado_da_renda()`, `acumula_entre_ciclos()` e `dica()`; `Casa.desfazer()` chama `Acao.desfazer()` em 9 classes |
| Classe abstrata | `Caixinha` e `Lancamento` (métodos concretos + abstratos, módulo `abc`) |
| Interfaces | Só métodos abstratos: `Repositorio` (2 implementações), `Classificador` (2), `Acao` (9) |
| Composição / agregação | `Casa` compõe caixinhas, lançamentos, parcelamentos e a pilha; `Estado` agrega `Repositorio` e `Classificador`; `Gasto` se associa a `Caixinha` |
| Exceções | Hierarquia própria em `modelos/erros.py`; `try/except/else/finally` e `raise ... from` em `repositorio.py`; recuperação de arquivo corrompido em `Estado` |
| `with` / `__enter__` / `__exit__` | `Transacao` (usada em `Estado.alterar`) e `GravadorEmSegundoPlano`; `with open` na persistência |
| Threads | `GravadorEmSegundoPlano`: thread consumidora + `Queue` + `Lock`, encerrada com `join()`; teste com 30 threads em `tests/test_concorrencia.py` |
| Sobrecarga de operadores | `Dinheiro`: `+`, `-`, `*`, `<`, `str()` |
| Métodos de classe / fábrica | `Dinheiro.de_texto()`, `Caixinha.criar()`, `Caixinha.de_dict()`, `CicloFinanceiro.da_data()` |
| Imutabilidade | `Dinheiro`, `CicloFinanceiro` e `Parcela` são `dataclass(frozen=True)` |
| Padrão de projeto Command | `modelos/acoes.py` + Desfazer |
| Padrão Repository | `repositorio.py` |
| Padrão Factory | `Caixinha.criar()` / `Caixinha.de_dict()` com registro automático por `__init_subclass__` |

### Componente de IA

`app/ia/classificador.py` sugere a caixinha de um gasto pela descrição,
aprendendo com o histórico da casa. Duas estratégias implementam a interface
`Classificador`:

- **KNN** (k = 3) com similaridade de Jaccard entre palavras e voto ponderado;
- **Naive Bayes** multinomial com suavização de Laplace.

`avaliar()` compara as duas por validação "deixa um de fora". Nos dados de
exemplo: KNN 100% e Naive Bayes 90,6% de acerto. Endpoints:
`GET /api/ia/sugestao?descricao=...` e `GET /api/ia/avaliacao`.

### Estrutura de Dados

| Estrutura / algoritmo | Onde | Complexidade |
|---|---|---|
| Pilha (lista encadeada) | `estruturas/pilha.py`: histórico do Desfazer | empilhar/desempilhar O(1) |
| Heap / fila de prioridade | `estruturas/fila_prioridade.py`: próximos vencimentos | inserir/remover O(log n) |
| Merge sort | `estruturas/ordenacao.py`: ordenação dos gastos | O(n log n), estável |
| Busca binária | `estruturas/busca.py`: gastos de um ciclo, inserção ordenada | O(log n) |
| Tabela hash (`dict`) | `Casa._caixinhas`, `Casa._parcelamentos`: acesso por id | O(1) em média |
| Lista ordenada | `Casa._gastos`, `Casa._entradas`, mantidas por data | busca O(log n) |

## Regras de negócio principais

- **Dinheiro em centavos inteiros.** `0.1 + 0.2` em ponto flutuante dá
  `0.30000000000000004`; por isso todo valor é guardado como `int` em centavos.
- **Dinheiro livre** = o que entrou no ciclo − o que já tem destino. Um real
  tem destino quando está reservado no aporte de uma caixinha ou quando já foi
  gasto além do que estava reservado.
- **Caixinha sem aporte:** os gastos dela saem direto do dinheiro livre.
- **Reserva:** só o valor guardado sai da renda; sacar da reserva não consome
  a renda do mês.
- **Ritmo:** compara a porcentagem do previsto que já foi gasta com a
  porcentagem do ciclo que já passou (margem de 10 pontos).
- **Parcelas:** a última parcela absorve a diferença do arredondamento; um
  vencimento no dia 31 cai no último dia dos meses mais curtos.

## Documentação (UML e relatório)

<p align="center">
  <img src="docs/uml/diagrama-classes-final-1-dominio.svg" width="900" alt="Diagrama de classes final: domínio">
</p>

Os diagramas e o relatório são gerados a partir do código:

```bash
pip install -r requirements-docs.txt
python docs/ferramentas/gerar_uml.py        # docs/uml/*.svg e *.pdf
python docs/ferramentas/gerar_relatorio.py  # docs/relatorio-tecnico.pdf
```
