"""Mini desenhista de diagramas de classes UML (usa reportlab).

Cada diagrama é uma lista de ``Classe`` (caixas) e ``Ligacao`` (setas).
As coordenadas são em pontos, com a origem no canto SUPERIOR esquerdo.

Notação usada:
    +  público      #  protegido (prefixo ``_`` no Python)
    itálico = abstrato    sublinhado não é usado; ``{classe}`` = atributo de classe
    herança  ———▷     realização (interface)  - - -▷
    composição ◆———   agregação ◇———   associação ———>   dependência - - ->
"""

from dataclasses import dataclass, field
from pathlib import Path

from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.shapes import Drawing, Line, PolyLine, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

# ----------------------------------------------------------------- fontes

FONTE, FONTE_B, FONTE_I, FONTE_BI = "Helvetica", "Helvetica-Bold", "Helvetica-Oblique", "Helvetica-BoldOblique"
_PASTA_FONTES = Path("C:/Windows/Fonts")
if (_PASTA_FONTES / "segoeui.ttf").exists():
    for nome, arquivo in [("Segoe", "segoeui"), ("SegoeB", "segoeuib"), ("SegoeI", "segoeuii"), ("SegoeBI", "segoeuiz")]:
        pdfmetrics.registerFont(TTFont(nome, str(_PASTA_FONTES / f"{arquivo}.ttf")))
    FONTE, FONTE_B, FONTE_I, FONTE_BI = "Segoe", "SegoeB", "SegoeI", "SegoeBI"
    registerFontFamily("Segoe", normal="Segoe", bold="SegoeB", italic="SegoeI", boldItalic="SegoeBI")

# ----------------------------------------------------------------- cores

TINTA = colors.HexColor("#1f2933")
LINHA = colors.HexColor("#3e4c59")
SUAVE = colors.HexColor("#616e7c")
CORES = {
    "dominio": (colors.HexColor("#e6f6ff"), colors.HexColor("#0b69a3")),
    "abstrata": (colors.HexColor("#fff3c4"), colors.HexColor("#b88b00")),
    "interface": (colors.HexColor("#ffe3ec"), colors.HexColor("#ab0f4c")),
    "valor": (colors.HexColor("#e3f9e5"), colors.HexColor("#207227")),
    "servico": (colors.HexColor("#eae2f8"), colors.HexColor("#5a3dad")),
    "estrutura": (colors.HexColor("#f0f4f8"), colors.HexColor("#486581")),
    "erro": (colors.HexColor("#ffeeee"), colors.HexColor("#c22c2c")),
    "externa": (colors.HexColor("#f5f7fa"), colors.HexColor("#9aa5b1")),
}

TAM_NOME, TAM_MEMBRO, ALTURA_LINHA, MARGEM = 10, 7.6, 10.2, 6


@dataclass
class Classe:
    nome: str
    atributos: list[str] = field(default_factory=list)
    metodos: list[str] = field(default_factory=list)
    estereotipo: str | None = None
    estilo: str = "dominio"
    abstrata: bool = False
    x: float = 0
    y: float = 0
    largura: float | None = None

    # Métodos abstratos são escritos com "*" no fim e saem em itálico.

    def medir(self) -> None:
        textos = [(self.nome, FONTE_B, TAM_NOME)]
        if self.estereotipo:
            textos.append((f"«{self.estereotipo}»", FONTE, TAM_MEMBRO))
        textos += [(m.rstrip("*"), FONTE, TAM_MEMBRO) for m in self.atributos + self.metodos]
        minima = max(pdfmetrics.stringWidth(t, f, s) for t, f, s in textos) + 2 * MARGEM
        self.largura = max(self.largura or 0, minima, 90)

    @property
    def altura_cabecalho(self) -> float:
        return 18 + (11 if self.estereotipo else 0)

    @property
    def altura(self) -> float:
        h = self.altura_cabecalho
        h += max(len(self.atributos), 0) * ALTURA_LINHA + 6
        h += len(self.metodos) * ALTURA_LINHA + 6 if self.metodos else 0
        return h

    # pontos de conexão -------------------------------------------------
    def porta(self, lado: str, frac: float = 0.5) -> tuple[float, float]:
        if self.largura is None:
            self.medir()
        w, h = self.largura, self.altura
        return {
            "top": (self.x + w * frac, self.y),
            "bottom": (self.x + w * frac, self.y + h),
            "left": (self.x, self.y + h * frac),
            "right": (self.x + w, self.y + h * frac),
        }[lado]


@dataclass
class Ligacao:
    origem: str
    destino: str
    tipo: str  # heranca | realizacao | composicao | agregacao | associacao | dependencia
    lado_o: str | None = None
    lado_d: str | None = None
    frac_o: float = 0.5
    frac_d: float = 0.5
    via: list[tuple[float, float]] = field(default_factory=list)
    meio: float | None = None  # coordenada do "barramento" da ligação em L/Z
    mult_o: str | None = None
    mult_d: str | None = None
    rotulo: str | None = None
    pos_rotulo: float = 0.5


@dataclass
class Nota:
    texto: list[str]
    x: float
    y: float


@dataclass
class Diagrama:
    titulo: str
    subtitulo: str
    largura: float
    altura: float
    classes: list[Classe]
    ligacoes: list[Ligacao]
    notas: list[Nota] = field(default_factory=list)

    def desenhar(self) -> Drawing:
        d = Drawing(self.largura, self.altura)
        H = self.altura
        por_nome = {c.nome: c for c in self.classes}
        for c in self.classes:
            c.medir()

        def p(x: float, y: float) -> tuple[float, float]:
            return x, H - y

        d.add(Rect(0, 0, self.largura, H, fillColor=colors.white, strokeColor=None))
        d.add(String(*p(24, 34), self.titulo, fontName=FONTE_B, fontSize=18, fillColor=TINTA))
        d.add(String(*p(24, 52), self.subtitulo, fontName=FONTE, fontSize=9.5, fillColor=SUAVE))

        # ligações primeiro (as caixas ficam por cima)
        for lig in self.ligacoes:
            _desenhar_ligacao(d, lig, por_nome[lig.origem], por_nome[lig.destino], p)

        for c in self.classes:
            _desenhar_classe(d, c, p)

        for n in self.notas:
            _desenhar_nota(d, n, p)
        _legenda(d, p, self.largura, H)
        return d


# ----------------------------------------------------------------- desenho


def _desenhar_classe(d: Drawing, c: Classe, p) -> None:
    fundo, borda = CORES[c.estilo]
    x, y, w, h = c.x, c.y, c.largura, c.altura
    d.add(Rect(x + 2.5, H_flip(p, y + h + 2.5), w, h, fillColor=colors.HexColor("#d9dee4"), strokeColor=None))
    d.add(Rect(x, H_flip(p, y + h), w, h, fillColor=colors.white, strokeColor=borda, strokeWidth=1.1))
    d.add(Rect(x, H_flip(p, y + c.altura_cabecalho), w, c.altura_cabecalho, fillColor=fundo, strokeColor=borda, strokeWidth=1.1))
    yy = y + 6
    if c.estereotipo:
        yy += 9
        d.add(String(*p(x + w / 2, yy), f"«{c.estereotipo}»", fontName=FONTE, fontSize=TAM_MEMBRO, fillColor=SUAVE, textAnchor="middle"))
    yy += 11
    d.add(String(*p(x + w / 2, yy), c.nome, fontName=FONTE_BI if c.abstrata else FONTE_B, fontSize=TAM_NOME, fillColor=TINTA, textAnchor="middle"))
    yy = y + c.altura_cabecalho + 3
    for a in c.atributos:
        yy += ALTURA_LINHA
        d.add(String(*p(x + MARGEM, yy - 2.5), a, fontName=FONTE, fontSize=TAM_MEMBRO, fillColor=TINTA))
    yy += 3
    if c.metodos:
        d.add(Line(*p(x, yy), *p(x + w, yy), strokeColor=borda, strokeWidth=0.8))
        yy += 3
        for m in c.metodos:
            yy += ALTURA_LINHA
            abstrato = m.endswith("*")
            d.add(String(*p(x + MARGEM, yy - 2.5), m.rstrip("*"), fontName=FONTE_I if abstrato else FONTE, fontSize=TAM_MEMBRO, fillColor=TINTA))


def H_flip(p, y: float) -> float:
    return p(0, y)[1]


def _auto_lados(o: Classe, dd: Classe) -> tuple[str, str]:
    if o.y >= dd.y + dd.altura:
        return "top", "bottom"
    if dd.y >= o.y + o.altura:
        return "bottom", "top"
    return ("right", "left") if o.x < dd.x else ("left", "right")


def _caminho(lig: Ligacao, o: Classe, dd: Classe) -> list[tuple[float, float]]:
    lo, ld = lig.lado_o, lig.lado_d
    if lo is None or ld is None:
        a, b = _auto_lados(o, dd)
        lo, ld = lo or a, ld or b
    p1, p2 = o.porta(lo, lig.frac_o), dd.porta(ld, lig.frac_d)
    pts = [p1, *lig.via]
    ultimo = pts[-1]
    vertical_o = lo in ("top", "bottom")
    vertical_d = ld in ("top", "bottom")
    if not lig.via:
        if vertical_o and vertical_d and abs(p1[0] - p2[0]) > 0.5:
            ym = lig.meio if lig.meio is not None else (p1[1] + p2[1]) / 2
            pts += [(p1[0], ym), (p2[0], ym)]
        elif not vertical_o and not vertical_d and abs(p1[1] - p2[1]) > 0.5:
            xm = lig.meio if lig.meio is not None else (p1[0] + p2[0]) / 2
            pts += [(xm, p1[1]), (xm, p2[1])]
        elif vertical_o and not vertical_d:
            pts.append((p1[0], p2[1]))
        elif not vertical_o and vertical_d:
            pts.append((p2[0], p1[1]))
    else:
        # do último ponto "via" segue reto até a porta de destino
        if vertical_d and abs(ultimo[0] - p2[0]) > 0.5:
            pts.append((p2[0], ultimo[1]))
        elif not vertical_d and abs(ultimo[1] - p2[1]) > 0.5:
            pts.append((ultimo[0], p2[1]))
    pts.append(p2)
    return pts


def _desenhar_ligacao(d: Drawing, lig: Ligacao, o: Classe, dd: Classe, p) -> None:
    pts = _caminho(lig, o, dd)
    tracejada = lig.tipo in ("realizacao", "dependencia")
    planos = [c for xy in pts for c in p(*xy)]
    d.add(PolyLine(planos, strokeColor=LINHA, strokeWidth=0.9, strokeDashArray=[4, 3] if tracejada else None))

    def ponta(a, b):  # direção unitária de a para b
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = max((dx * dx + dy * dy) ** 0.5, 1e-6)
        return dx / n, dy / n

    if lig.tipo in ("heranca", "realizacao"):
        ux, uy = ponta(pts[-2], pts[-1])
        bx, by = pts[-1][0] - ux * 11, pts[-1][1] - uy * 11
        tri = [pts[-1], (bx - uy * 6.5, by + ux * 6.5), (bx + uy * 6.5, by - ux * 6.5)]
        d.add(Polygon([c for xy in tri for c in p(*xy)], fillColor=colors.white, strokeColor=LINHA, strokeWidth=0.9))
    if lig.tipo in ("composicao", "agregacao"):
        ux, uy = ponta(pts[1], pts[0])
        tip = pts[0]
        m = (tip[0] - ux * 8, tip[1] - uy * 8)
        fim = (tip[0] - ux * 16, tip[1] - uy * 16)
        losango = [tip, (m[0] - uy * 5, m[1] + ux * 5), fim, (m[0] + uy * 5, m[1] - ux * 5)]
        cheio = LINHA if lig.tipo == "composicao" else colors.white
        d.add(Polygon([c for xy in losango for c in p(*xy)], fillColor=cheio, strokeColor=LINHA, strokeWidth=0.9))
    if lig.tipo in ("associacao", "dependencia"):
        ux, uy = ponta(pts[-2], pts[-1])
        tip = pts[-1]
        for s in (1, -1):
            q = (tip[0] - ux * 9 + s * uy * 4.5, tip[1] - uy * 9 - s * ux * 4.5)
            d.add(Line(*p(*tip), *p(*q), strokeColor=LINHA, strokeWidth=0.9))

    def rotulo_perto(a, b, texto, recuo=22):
        ux, uy = ponta(a, b)
        x, y = a[0] + ux * recuo, a[1] + uy * recuo
        # desloca para o lado da linha
        ox, oy = (5, -3) if abs(uy) > abs(ux) else (0, -4)
        d.add(String(*p(x + ox, y + oy), texto, fontName=FONTE, fontSize=7.5, fillColor=SUAVE))

    if lig.mult_o:
        rotulo_perto(pts[0], pts[1], lig.mult_o)
    if lig.mult_d:
        rotulo_perto(pts[-1], pts[-2], lig.mult_d)
    if lig.rotulo:
        # rótulo no meio do maior segmento
        segs = list(zip(pts, pts[1:]))
        a, b = max(segs, key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
        t = lig.pos_rotulo
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        w = pdfmetrics.stringWidth(lig.rotulo, FONTE_I, 7.5)
        d.add(Rect(*p(x - w / 2 - 2, y + 3), w + 4, 10, fillColor=colors.white, strokeColor=None))
        d.add(String(*p(x, y), lig.rotulo, fontName=FONTE_I, fontSize=7.5, fillColor=SUAVE, textAnchor="middle"))


def _desenhar_nota(d: Drawing, n: Nota, p) -> None:
    w = max(pdfmetrics.stringWidth(t, FONTE, 7.8) for t in n.texto) + 14
    h = len(n.texto) * 10.5 + 9
    d.add(Rect(n.x, H_flip(p, n.y + h), w, h, fillColor=colors.HexColor("#fffbea"), strokeColor=colors.HexColor("#d9b44a"), strokeWidth=0.8))
    for i, t in enumerate(n.texto):
        d.add(String(*p(n.x + 7, n.y + 13 + i * 10.5), t, fontName=FONTE, fontSize=7.8, fillColor=TINTA))


def _legenda(d: Drawing, p, largura: float, H: float) -> None:
    x0, y0 = largura - 330, 18
    itens = [
        ("+ público   # protegido (_x)   itálico = abstrato   {classe} = atributo de classe", None),
    ]
    d.add(String(*p(x0, y0 + 10), itens[0][0], fontName=FONTE, fontSize=7.5, fillColor=SUAVE))
    cx = x0
    for nome, (fundo, borda) in [
        ("domínio", CORES["dominio"]), ("abstrata", CORES["abstrata"]), ("interface", CORES["interface"]),
        ("valor", CORES["valor"]), ("serviço", CORES["servico"]), ("estrutura", CORES["estrutura"]),
        ("exceção", CORES["erro"]),
    ]:
        d.add(Rect(*p(cx, y0 + 26), 9, 9, fillColor=fundo, strokeColor=borda, strokeWidth=0.8))
        d.add(String(*p(cx + 12, y0 + 25), nome, fontName=FONTE, fontSize=7.5, fillColor=SUAVE))
        cx += 13 + pdfmetrics.stringWidth(nome, FONTE, 7.5) + 8


# ----------------------------------------------------------------- exportar


def exportar(diagramas: list[tuple[str, Diagrama]], pasta: Path, pdf_unico: str) -> list[Path]:
    """Grava cada diagrama em SVG e todos juntos num PDF (uma página cada)."""
    pasta.mkdir(parents=True, exist_ok=True)
    gerados = []
    desenhos = [(nome, dg.desenhar()) for nome, dg in diagramas]
    for nome, desenho in desenhos:
        caminho = pasta / f"{nome}.svg"
        renderSVG.drawToFile(desenho, str(caminho))
        gerados.append(caminho)
    caminho_pdf = pasta / pdf_unico
    c = canvas.Canvas(str(caminho_pdf))
    c.setTitle(pdf_unico.removesuffix(".pdf"))
    for _, desenho in desenhos:
        c.setPageSize((desenho.width, desenho.height))
        renderPDF.draw(desenho, c, 0, 0)
        c.showPage()
    c.save()
    gerados.append(caminho_pdf)
    return gerados
