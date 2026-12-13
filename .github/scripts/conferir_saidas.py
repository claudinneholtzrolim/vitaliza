"""Apoio à revisão de PR: fotografa saídas, compara duas fotos e confere os brutos.

Usado pelo roteiro "Revisar o PR de um colega" do AGENTS.md. Rode sempre na
raiz do repositório. O primeiro comando copia este script para a pasta da
revisão (P), fora do Git, para ele continuar disponível depois de trocar de
branch; os demais usam essa cópia:

    python .github/scripts/conferir_saidas.py preparar P
    python P/conferir_saidas.py fotografar P/main
    python P/conferir_saidas.py comparar P/main P/pr --saida P/comparacao.md
    python P/conferir_saidas.py brutos --conferir P/brutos.json

A foto copia dados/processados, dados/saidas e saidas/ para a pasta indicada.
A comparação diz, arquivo a arquivo, o que mudou: em CSV e parquet compara o
conteúdo (não os bytes), em JSON aponta as chaves que mudaram e em PDF compara
o texto, porque os bytes mudam a cada exportação. Números que diferem menos de
uma parte por milhão contam como equivalentes. Sai com código 1 quando há
diferença, o que não é erro: diferença esperada se explica no comentário.
"""

import argparse
import difflib
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path

# A raiz é a pasta de onde o comando é chamado, não a do script, porque a
# cópia do script mora em dados/revisao/.
RAIZ = Path.cwd()
BRUTOS = RAIZ / "dados" / "brutos"
PASTAS_FOTOGRAFADAS = {
    "dados_processados": RAIZ / "dados" / "processados",
    "dados_saidas": RAIZ / "dados" / "saidas",
    "saidas": RAIZ / "saidas",
}
EXTENSOES_TEXTO = {".md", ".txt", ".html", ".svg", ".py", ".yml", ".yaml"}
LIMITE_DETALHES = 15
# Números que diferem menos que isto contam como iguais: o mesmo código dá
# resultados diferentes na 7ª casa em máquinas diferentes (ordem de soma, BLAS).
TOLERANCIA_RELATIVA = 1e-6


def preparar(pasta: Path) -> int:
    if not BRUTOS.is_dir():
        print("dados/brutos/ não encontrado: rode na raiz do repositório, com os dados montados conforme o README.")
        return 2
    if pasta.exists():
        print(f"{pasta} já existe; use o sha atual do PR no nome da pasta para não misturar rodadas.")
        return 2
    pasta.mkdir(parents=True)
    shutil.copy2(Path(__file__), pasta / "conferir_saidas.py")
    print(f"Script copiado para {pasta / 'conferir_saidas.py'}.")
    return brutos(pasta / "brutos.json", None)


def fotografar(destino: Path) -> int:
    if destino.exists():
        print(f"{destino} já existe; escolha outra pasta para não misturar fotos.")
        return 2
    brutos_real = BRUTOS.resolve()
    if destino.resolve() == brutos_real or brutos_real in destino.resolve().parents:
        print("A foto não pode ficar dentro de dados/brutos/.")
        return 2
    for nome, origem in PASTAS_FOTOGRAFADAS.items():
        if origem.is_dir():
            shutil.copytree(origem, destino / nome)
    total = sum(1 for p in destino.rglob("*") if p.is_file())
    print(f"Foto em {destino}: {total} arquivos.")
    return 0


def hashes_dos_brutos() -> dict[str, str]:
    resultado = {}
    for caminho in sorted(BRUTOS.rglob("*")):
        if caminho.is_file():
            resumo = hashlib.sha256()
            with caminho.open("rb") as arquivo:
                for bloco in iter(lambda: arquivo.read(1 << 20), b""):
                    resumo.update(bloco)
            resultado[caminho.relative_to(BRUTOS).as_posix()] = resumo.hexdigest()
    return resultado


def brutos(gravar: Path | None, conferir: Path | None) -> int:
    if not BRUTOS.is_dir():
        print("dados/brutos/ não encontrado: monte os dados conforme o README.")
        return 2
    atuais = hashes_dos_brutos()
    if gravar:
        gravar.parent.mkdir(parents=True, exist_ok=True)
        gravar.write_text(json.dumps(atuais, indent=1), encoding="utf-8")
        print(f"{len(atuais)} arquivos de dados/brutos/ registrados em {gravar}.")
        return 0
    anteriores = json.loads(conferir.read_text(encoding="utf-8"))
    mudaram = sorted(k for k in anteriores.keys() & atuais.keys() if anteriores[k] != atuais[k])
    sumiram = sorted(anteriores.keys() - atuais.keys())
    surgiram = sorted(atuais.keys() - anteriores.keys())
    if not (mudaram or sumiram or surgiram):
        print(f"dados/brutos/ intacto: {len(atuais)} arquivos iguais ao registro.")
        return 0
    print("dados/brutos/ MUDOU durante a revisão:")
    for rotulo, lista in (("alterado", mudaram), ("apagado", sumiram), ("novo", surgiram)):
        for nome in lista:
            print(f"  - {rotulo}: {nome}")
    return 1


def _tabela(caminho: Path):
    import pandas as pd

    if caminho.suffix == ".parquet":
        return pd.read_parquet(caminho)
    return pd.read_csv(caminho, low_memory=False)


def _proximos(x, y) -> bool:
    if isinstance(x, bool) or isinstance(y, bool) or not all(isinstance(v, (int, float)) for v in (x, y)):
        return x == y
    return math.isclose(x, y, rel_tol=TOLERANCIA_RELATIVA, abs_tol=1e-12)


def _diferenca_tabela(a: Path, b: Path) -> tuple[bool, list[str]]:
    import numpy as np

    ta, tb = _tabela(a), _tabela(b)
    if ta.equals(tb):
        return True, ["mesmo conteúdo (bytes diferem)"]
    if ta.shape == tb.shape and list(ta.columns) == list(tb.columns):
        iguais = True
        for coluna in ta.columns:
            ca, cb = ta[coluna], tb[coluna]
            if ca.dtype.kind in "if" and cb.dtype.kind in "if":
                iguais &= bool(np.isclose(ca, cb, rtol=TOLERANCIA_RELATIVA, atol=1e-12, equal_nan=True).all())
            else:
                iguais &= ca.astype(str).equals(cb.astype(str))
        if iguais:
            return True, [f"mesmo conteúdo dentro da tolerância numérica ({TOLERANCIA_RELATIVA:g})"]
    linhas = []
    if ta.shape != tb.shape:
        linhas.append(f"formato {ta.shape} → {tb.shape}")
    so_a = [c for c in ta.columns if c not in tb.columns]
    so_b = [c for c in tb.columns if c not in ta.columns]
    if so_a:
        linhas.append(f"colunas removidas: {', '.join(map(str, so_a))}")
    if so_b:
        linhas.append(f"colunas novas: {', '.join(map(str, so_b))}")
    comuns = [c for c in ta.columns if c in tb.columns]
    numericas = [c for c in comuns if ta[c].dtype.kind in "if" and tb[c].dtype.kind in "if"]
    for coluna in numericas:
        soma_a, soma_b = float(ta[coluna].sum()), float(tb[coluna].sum())
        if not _proximos(soma_a, soma_b):
            linhas.append(f"soma de `{coluna}`: {soma_a:,.4f} → {soma_b:,.4f}")
    if ta.shape == tb.shape and list(ta.columns) == list(tb.columns):
        diferentes = (ta.astype(str).values != tb.astype(str).values).sum()
        linhas.append(f"{diferentes} células diferentes")
    return False, linhas[:LIMITE_DETALHES] or ["conteúdo difere (tipos ou ordem)"]


def _folhas(valor, prefixo=""):
    if isinstance(valor, dict):
        for chave, filho in valor.items():
            yield from _folhas(filho, f"{prefixo}.{chave}" if prefixo else str(chave))
    elif isinstance(valor, list):
        for indice, filho in enumerate(valor):
            yield from _folhas(filho, f"{prefixo}[{indice}]")
    else:
        yield prefixo, valor


def _diferenca_json(a: Path, b: Path) -> tuple[bool, list[str]]:
    fa = dict(_folhas(json.loads(a.read_text(encoding="utf-8"))))
    fb = dict(_folhas(json.loads(b.read_text(encoding="utf-8"))))
    if fa == fb:
        return True, ["mesmo conteúdo (formatação difere)"]
    ausente = "—ausente—"
    linhas = []
    for chave in sorted(fa.keys() | fb.keys()):
        va, vb = fa.get(chave, ausente), fb.get(chave, ausente)
        if not _proximos(va, vb):
            linhas.append(f"`{chave}`: {va} → {vb}")
    if not linhas:
        return True, [f"mesmo conteúdo dentro da tolerância numérica ({TOLERANCIA_RELATIVA:g})"]
    extra = len(linhas) - LIMITE_DETALHES
    return False, linhas[:LIMITE_DETALHES] + ([f"... e mais {extra} chaves"] if extra > 0 else [])


def _texto_pdf(caminho: Path) -> str:
    from pypdf import PdfReader

    return "\n".join(pagina.extract_text() or "" for pagina in PdfReader(caminho).pages)


def _diferenca_texto(texto_a: str, texto_b: str) -> tuple[bool, list[str]]:
    if texto_a == texto_b:
        return True, ["mesmo texto (bytes diferem: metadados ou data de exportação)"]
    diff = [
        linha
        for linha in difflib.unified_diff(texto_a.splitlines(), texto_b.splitlines(), lineterm="", n=0)
        if linha.startswith(("+", "-")) and not linha.startswith(("+++", "---"))
    ]
    return False, [f"{len(diff)} linhas mudaram"] + [f"`{linha[:160]}`" for linha in diff[:LIMITE_DETALHES]]


def diferenca(a: Path, b: Path) -> tuple[bool, list[str]]:
    """Diz se dois arquivos de bytes diferentes são equivalentes e o que mudou."""
    sufixo = a.suffix.lower()
    try:
        if sufixo in {".csv", ".parquet"}:
            return _diferenca_tabela(a, b)
        if sufixo == ".json":
            return _diferenca_json(a, b)
        if sufixo == ".pdf":
            return _diferenca_texto(_texto_pdf(a), _texto_pdf(b))
        if sufixo in EXTENSOES_TEXTO:
            return _diferenca_texto(a.read_text(encoding="utf-8"), b.read_text(encoding="utf-8"))
    except Exception as erro:  # um arquivo ilegível não interrompe o relatório
        return False, [f"não foi possível comparar o conteúdo ({type(erro).__name__}: {erro})"]
    return False, ["bytes diferem"]


def comparar(pasta_a: Path, pasta_b: Path, saida: Path | None) -> int:
    def arquivos(pasta):
        return {p.relative_to(pasta).as_posix(): p for p in pasta.rglob("*") if p.is_file()}

    ga, gb = arquivos(pasta_a), arquivos(pasta_b)
    so_a, so_b = sorted(ga.keys() - gb.keys()), sorted(gb.keys() - ga.keys())
    iguais, equivalentes, diferentes = [], {}, {}
    for nome in sorted(ga.keys() & gb.keys()):
        if ga[nome].read_bytes() == gb[nome].read_bytes():
            iguais.append(nome)
            continue
        equivalente, detalhes = diferenca(ga[nome], gb[nome])
        (equivalentes if equivalente else diferentes)[nome] = detalhes

    linhas = [
        f"# Comparação de saídas: `{pasta_a}` → `{pasta_b}`",
        "",
        "| Situação | Arquivos |",
        "|---|---|",
        f"| Idênticos | {len(iguais)} |",
        f"| Equivalentes (só formato, metadados ou ruído numérico) | {len(equivalentes)} |",
        f"| Com diferença | {len(diferentes)} |",
        f"| Só em `{pasta_a.name}` | {len(so_a)} |",
        f"| Só em `{pasta_b.name}` | {len(so_b)} |",
    ]
    if diferentes:
        linhas += ["", "## Com diferença", ""]
        for nome, detalhes in diferentes.items():
            linhas.append(f"- `{nome}`")
            linhas += [f"  - {d}" for d in detalhes]
    if equivalentes:
        linhas += ["", "## Equivalentes", ""]
        linhas += [f"- `{nome}`: {detalhes[0]}" for nome, detalhes in equivalentes.items()]
    for titulo, lista in ((f"Só em `{pasta_a.name}`", so_a), (f"Só em `{pasta_b.name}`", so_b)):
        if lista:
            linhas += ["", f"## {titulo}", ""] + [f"- `{n}`" for n in lista]
    relatorio = "\n".join(linhas) + "\n"
    if saida:
        saida.parent.mkdir(parents=True, exist_ok=True)
        saida.write_text(relatorio, encoding="utf-8")
    print(relatorio)
    sem_diferenca = not (diferentes or so_a or so_b)
    return 0 if sem_diferenca else 1


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # acentos e setas no terminal do Windows
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="comando", required=True)
    p_prep = sub.add_parser("preparar", help="cria a pasta da revisão, copia este script e grava os hashes dos brutos")
    p_prep.add_argument("pasta", type=Path)
    p_foto = sub.add_parser("fotografar", help="copia as saídas atuais para uma pasta")
    p_foto.add_argument("destino", type=Path)
    p_comp = sub.add_parser("comparar", help="compara duas fotos")
    p_comp.add_argument("a", type=Path)
    p_comp.add_argument("b", type=Path)
    p_comp.add_argument("--saida", type=Path, help="grava o relatório em Markdown")
    p_brutos = sub.add_parser("brutos", help="registra ou confere os hashes de dados/brutos/")
    grupo = p_brutos.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--gravar", type=Path)
    grupo.add_argument("--conferir", type=Path)
    args = parser.parse_args(argv)
    if args.comando == "preparar":
        return preparar(args.pasta)
    if args.comando == "fotografar":
        return fotografar(args.destino)
    if args.comando == "comparar":
        return comparar(args.a, args.b, args.saida)
    return brutos(args.gravar, args.conferir)


if __name__ == "__main__":
    sys.exit(main())
