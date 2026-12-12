"""Verifica a higiene dos arquivos que estão (ou vão estar) no Git.

Roda no PR (GitHub Actions) e localmente antes de cada commit:

    python3 .github/scripts/verificar_higiene.py

Recusa: arquivo em dados/, compactados e .env, arquivo acima de 5 MB e
notebook com saída. Usa só a biblioteca padrão, para rodar em qualquer ambiente.
"""

import json
import subprocess
import sys
from pathlib import Path

LIMITE_BYTES = 5 * 1024 * 1024
EXTENSOES_PROIBIDAS = (".zip", ".rar", ".7z", ".tar", ".gz", ".tgz")


def arquivos_no_indice() -> list[str]:
    saida = subprocess.run(
        ["git", "ls-files", "--cached", "-z"],
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    return [caminho for caminho in saida.split("\0") if caminho]


def problemas_do_notebook(caminho: Path) -> list[str]:
    try:
        notebook = json.loads(caminho.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as erro:
        return [f"notebook ilegível ({erro})"]
    celulas_com_saida = [
        indice
        for indice, celula in enumerate(notebook.get("cells", []), start=1)
        if celula.get("cell_type") == "code"
        and (celula.get("outputs") or celula.get("execution_count") is not None)
    ]
    if not celulas_com_saida:
        return []
    lista = ", ".join(str(i) for i in celulas_com_saida[:10])
    return [f"células com saída: {lista} (limpe com nbconvert --clear-output)"]


def main() -> int:
    problemas: list[tuple[str, str]] = []
    for nome in arquivos_no_indice():
        caminho = Path(nome)
        if nome.startswith("dados/"):
            problemas.append((nome, "dados/ fica fora do Git"))
            continue
        if nome.lower().endswith(EXTENSOES_PROIBIDAS):
            problemas.append((nome, "arquivo compactado não entra no Git"))
        if caminho.name == ".env" or caminho.name.startswith(".env."):
            problemas.append((nome, "arquivo de segredos não entra no Git"))
        if not caminho.is_file():
            continue
        if caminho.stat().st_size > LIMITE_BYTES:
            tamanho = caminho.stat().st_size / 1024 / 1024
            problemas.append((nome, f"{tamanho:.1f} MB, acima do limite de 5 MB"))
        if caminho.suffix == ".ipynb":
            problemas.extend((nome, p) for p in problemas_do_notebook(caminho))

    if not problemas:
        print("Higiene ok.")
        return 0
    print("Higiene recusada:")
    for nome, motivo in problemas:
        print(f"  - {nome}: {motivo}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
