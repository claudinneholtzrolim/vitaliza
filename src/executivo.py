"""Gera o relatório executivo do grupo a partir das saídas agregadas das frentes.

Uso: python src/executivo.py (depois de python src/reproduzir_entrega_s10.py).
Saída: saidas/executivo/Executivo_Vitaliza.md.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAIDA = ROOT / "saidas" / "executivo"


def pendente(issue, texto):
    return f"> **Pendente (#{issue}):** {texto}"


def montar():
    secoes = [
        "# Vitaliza: quem são os assinantes e o que muda",
        "Corte da análise: 30/09/2026.",
        "## 1. A base no corte",
        pendente(28, "pagantes, churn histórico e qualidade dos dados."),
        "## 2. O que a exploração mostrou",
        pendente(16, "distribuição das oito variáveis do agrupamento e o motivo de cada tratamento."),
        "## 3. Quatro segmentos",
        pendente(28, "tamanho e retrato de cada segmento, com os nomes decididos pelo grupo (#15)."),
        "## 4. O que cada segmento muda para a Vitaliza",
        pendente(24, "implicações para produto, conteúdo e comunicação por segmento."),
        "## 5. Churn e valor por segmento",
        pendente(27, "churn, renovação desligada e contribuição por segmento."),
        "## 6. O que fazer agora",
        pendente(28, "decisões que a Vitaliza pode tomar com o que já se sabe."),
    ]
    return "\n\n".join(secoes) + "\n"


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "Executivo_Vitaliza.md").write_text(montar(), encoding="utf-8")
    print(f"Executivo gravado em {SAIDA.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
