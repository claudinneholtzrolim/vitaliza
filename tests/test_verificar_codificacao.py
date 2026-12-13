"""Testes do verificador de codificação (.github/scripts/verificar_codificacao.py)."""

import importlib.util
import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

CAMINHO = Path(__file__).resolve().parents[1] / ".github" / "scripts" / "verificar_codificacao.py"
spec = importlib.util.spec_from_file_location("verificar_codificacao", CAMINHO)
verificar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verificar)


def linhas_acusadas(codigo: str) -> list[int]:
    return [no.lineno for no in verificar.chamadas_sem_encoding(codigo)]


class VerificarCodificacaoTest(unittest.TestCase):
    def test_acusa_texto_sem_encoding(self):
        codigo = "\n".join([
            "(ROOT / 'a.md').read_text()",
            "(ROOT / 'a.md').write_text(texto)",
            "open('a.csv')",
            "open('a.csv', 'w')",
            "caminho.open()",
            "subprocess.run(['git', 'log'], text=True)",
        ])
        self.assertEqual(linhas_acusadas(codigo), [1, 2, 3, 4, 5, 6])

    def test_aceita_encoding_e_modo_binario(self):
        codigo = "\n".join([
            "(ROOT / 'a.md').read_text(encoding='utf-8')",
            "(ROOT / 'a.md').write_text(texto, encoding='utf-8')",
            "open('a.csv', encoding='utf-8')",
            "open('a.pdf', 'rb')",
            "caminho.open('wb')",
            "caminho.read_bytes()",
            "webbrowser.open(endereco)",
            "subprocess.run(['git', 'log'], text=True, encoding='utf-8')",
            "subprocess.run(['git', 'log'], capture_output=True)",
        ])
        self.assertEqual(linhas_acusadas(codigo), [])

    def test_repositorio_sem_pendencias(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(verificar.main(), 0)


if __name__ == "__main__":
    unittest.main()
