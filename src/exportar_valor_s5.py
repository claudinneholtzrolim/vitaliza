"""Exporta o relatório de valor e priorização (S5) para PDF, em qualquer sistema.

Substitui o antigo exportar_valor_s5.swift, que só rodava no macOS. Lê
dados/saidas/s5_valor_priorizacao/John_Valor_Priorizacao_S5.md, gerado por
valor_priorizacao_s5.py, e grava o PDF ao lado. Execute da raiz:

    python src/exportar_valor_s5.py
"""
import re
from pathlib import Path
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
PASTA = ROOT / "dados/saidas/s5_valor_priorizacao"
ENTRADA = PASTA / "John_Valor_Priorizacao_S5.md"
SAIDA = PASTA / "John_Valor_Priorizacao_S5.pdf"

LARGURA, ALTURA = A4
MARGEM = 43
TINTA = colors.Color(0.11, 0.18, 0.24)
AZUL = colors.Color(0.02, 0.44, 0.48)
CLARO = colors.Color(0.93, 0.96, 0.97)

FONTES = Path(reportlab.__file__).parent / "fonts"
pdfmetrics.registerFont(TTFont("Vera", str(FONTES / "Vera.ttf")))
pdfmetrics.registerFont(TTFont("VeraBold", str(FONTES / "VeraBd.ttf")))
pdfmetrics.registerFontFamily("Vera", normal="Vera", bold="VeraBold", italic="Vera", boldItalic="VeraBold")

ESTILOS = {
    "corpo": ParagraphStyle("corpo", fontName="Vera", fontSize=9.5, leading=13, textColor=TINTA, spaceAfter=8),
    "titulo": ParagraphStyle("titulo", fontName="VeraBold", fontSize=24, leading=29, textColor=AZUL,
                             spaceBefore=8, spaceAfter=10),
    "secao": ParagraphStyle("secao", fontName="VeraBold", fontSize=14, leading=18, textColor=AZUL,
                            spaceBefore=8, spaceAfter=10),
    "celula": ParagraphStyle("celula", fontName="Vera", fontSize=7.9, leading=10.5, textColor=TINTA),
    "cabecalho": ParagraphStyle("cabecalho", fontName="VeraBold", fontSize=7.9, leading=10.5,
                                textColor=colors.white),
}


def paragrafo(texto: str, estilo: str) -> Paragraph:
    texto = escape(texto.replace("`", ""))
    texto = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)
    return Paragraph(texto, ESTILOS[estilo])


def proporcoes(primeira: list[str]) -> list[float]:
    """Larguras das colunas, as mesmas do exportador original."""
    n = len(primeira)
    if primeira[0] == "Dimensão":
        return [0.15, 0.43, 0.12, 0.16, 0.14]
    if primeira[0] == "Fonte":
        return [0.20, 0.64, 0.16]
    if n == 6 and primeira[0] == "Persona":
        return [0.20, 0.11, 0.18, 0.16, 0.18, 0.17]
    return {
        2: [0.63, 0.37],
        3: [0.25, 0.53, 0.22],
        5: [0.14, 0.22, 0.14, 0.22, 0.28],
        6: [0.15, 0.37, 0.12, 0.13, 0.13, 0.10],
    }.get(n, [1 / n] * n)


def tabela(linhas: list[str]) -> Table:
    celulas = [
        [c.strip() for c in linha.strip().strip("|").split("|")]
        for linha in linhas
        if "---" not in linha
    ]
    util = LARGURA - 2 * MARGEM
    larguras = [util * p for p in proporcoes(celulas[0])]
    dados = [[paragrafo(c, "cabecalho") for c in celulas[0]]]
    dados += [[paragrafo(c, "celula") for c in linha] for linha in celulas[1:]]
    t = Table(dados, colWidths=larguras, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AZUL),
        ("BACKGROUND", (0, 1), (-1, -1), CLARO),
        ("GRID", (0, 0), (-1, -1), 1, colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def conteudo(texto: str) -> list:
    historia, linhas, i = [], texto.splitlines(), 0
    while i < len(linhas):
        linha = linhas[i].strip()
        if linha.startswith("|"):
            bloco = []
            while i < len(linhas) and linhas[i].startswith("|"):
                bloco.append(linhas[i])
                i += 1
            historia += [tabela(bloco), Spacer(1, 12)]
            continue
        if linha and not linha.startswith("<!--"):
            if linha.startswith("# "):
                historia.append(paragrafo(linha[2:], "titulo"))
            elif linha.startswith("## "):
                historia.append(paragrafo(linha[3:], "secao"))
            else:
                historia.append(paragrafo(linha, "corpo"))
        i += 1
    return historia


def moldura(canvas, doc) -> None:
    canvas.saveState()
    if doc.page > 1:
        canvas.setFont("VeraBold", 8)
        canvas.setFillColor(AZUL)
        canvas.drawString(MARGEM, ALTURA - 28, "VITALIZA  |  VALOR E PRIORIZAÇÃO")
    canvas.setStrokeColor(AZUL)
    canvas.setLineWidth(0.5)
    canvas.line(MARGEM, 35, LARGURA - MARGEM, 35)
    canvas.setFont("Vera", 7.5)
    canvas.setFillColor(TINTA)
    canvas.drawString(MARGEM, 22, "John  |  Semana 5  |  Corte: 30/09/2026")
    canvas.drawRightString(LARGURA - MARGEM, 22, str(doc.page))
    canvas.restoreState()


def main() -> None:
    texto = ENTRADA.read_text(encoding="utf-8")
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=MARGEM, rightMargin=MARGEM,
                            topMargin=MARGEM, bottomMargin=53, title=SAIDA.stem, author="John")
    doc.build(conteudo(texto), onFirstPage=moldura, onLaterPages=moldura)
    print(f"PDF: {SAIDA}\nPáginas: {doc.page}")


if __name__ == "__main__":
    main()
