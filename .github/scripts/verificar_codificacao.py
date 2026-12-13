"""Acusa leitura e escrita de texto sem encoding explícito.

No Windows, o Python lê e grava texto em cp1252 quando o código não diz o
contrário: gravar "→" ou "≥" dá erro e ler UTF-8 embaralha os acentos. Por
isso todo open(), Path.open(), read_text() e write_text() em modo texto, e
todo subprocess com text=True, precisa de encoding="utf-8". Roda no CI e localmente:

    python .github/scripts/verificar_codificacao.py

Cobre os .py de src/, app/, tests/ e .github/scripts/ e as células de código
dos notebooks. Usa só a biblioteca padrão. O ruff (PLW1514) não serve aqui:
ele não reconhece caminhos montados como ROOT / "arquivo" e deixa passar
quase todos os casos do projeto.
"""

import ast
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PASTAS = ("src", "app", "tests", ".github/scripts")
# Objetos cujo .open() não abre arquivo (webbrowser.open(url), por exemplo).
OPEN_QUE_NAO_E_ARQUIVO = {"webbrowser"}
# subprocess com text=True decodifica a saída pelo padrão do sistema, como open().
SUBPROCESSO = {"run", "check_output", "Popen", "call", "check_call"}


def _modo(chamada: ast.Call, posicao: int) -> str | None:
    for palavra in chamada.keywords:
        if palavra.arg == "mode" and isinstance(palavra.value, ast.Constant):
            return str(palavra.value.value)
    if len(chamada.args) > posicao and isinstance(chamada.args[posicao], ast.Constant):
        return str(chamada.args[posicao].value)
    return None


def chamadas_sem_encoding(codigo: str) -> list[ast.Call]:
    """Chamadas de texto sem encoding=, na ordem em que aparecem."""
    achados = []
    for no in ast.walk(ast.parse(codigo)):
        if not isinstance(no, ast.Call):
            continue
        if any(p.arg == "encoding" or p.arg is None for p in no.keywords):
            continue  # tem encoding, ou **kwargs que pode trazê-lo
        func = no.func
        # A posição do encoding quando passado sem nome: read_text(enc),
        # write_text(dados, enc), Path.open(modo, buffering, enc), open(arq, modo, buffering, enc).
        if isinstance(func, ast.Attribute) and func.attr == "read_text":
            if not no.args:
                achados.append(no)
        elif isinstance(func, ast.Attribute) and func.attr == "write_text":
            if len(no.args) < 2:
                achados.append(no)
        elif isinstance(func, ast.Attribute) and func.attr == "open":
            if isinstance(func.value, ast.Name) and func.value.id in OPEN_QUE_NAO_E_ARQUIVO:
                continue
            if "b" not in (_modo(no, 0) or "") and len(no.args) < 3:
                achados.append(no)
        elif isinstance(func, ast.Name) and func.id == "open":
            if "b" not in (_modo(no, 1) or "") and len(no.args) < 4:
                achados.append(no)
        elif isinstance(func, ast.Attribute) and func.attr in SUBPROCESSO:
            if any(p.arg in {"text", "universal_newlines"} and isinstance(p.value, ast.Constant)
                   and p.value.value is True for p in no.keywords):
                achados.append(no)
    return sorted(achados, key=lambda n: (n.lineno, n.col_offset))


def arquivos() -> list[Path]:
    lista = [p for pasta in PASTAS for p in sorted((RAIZ / pasta).rglob("*.py"))]
    return lista + sorted((RAIZ / "notebooks").glob("*.ipynb"))


def codigo_do_notebook(caminho: Path) -> list[tuple[int, str]]:
    notebook = json.loads(caminho.read_text(encoding="utf-8"))
    celulas = []
    for indice, celula in enumerate(notebook.get("cells", []), start=1):
        if celula.get("cell_type") == "code":
            fonte = "".join(celula.get("source", []))
            # comandos mágicos (%, !) não são Python
            fonte = "\n".join("" if l.lstrip().startswith(("%", "!")) else l for l in fonte.splitlines())
            celulas.append((indice, fonte))
    return celulas


def main() -> int:
    problemas = []
    for caminho in arquivos():
        nome = caminho.relative_to(RAIZ).as_posix()
        if caminho.suffix == ".ipynb":
            for indice, fonte in codigo_do_notebook(caminho):
                for no in chamadas_sem_encoding(fonte):
                    problemas.append(f"{nome} (célula {indice}, linha {no.lineno})")
        else:
            for no in chamadas_sem_encoding(caminho.read_text(encoding="utf-8")):
                problemas.append(f"{nome}:{no.lineno}")
    if not problemas:
        print("Codificação ok: toda leitura e escrita de texto declara encoding.")
        return 0
    print('Leitura ou escrita de texto sem encoding="utf-8":')
    for problema in problemas:
        print(f"  - {problema}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
