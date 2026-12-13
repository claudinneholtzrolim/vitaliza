"""Testes do apoio à revisão de PR (.github/scripts/conferir_saidas.py)."""

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

CAMINHO = Path(__file__).resolve().parents[1] / ".github" / "scripts" / "conferir_saidas.py"
spec = importlib.util.spec_from_file_location("conferir_saidas", CAMINHO)
conferir = importlib.util.module_from_spec(spec)
spec.loader.exec_module(conferir)


def escrever(pasta: Path, nome: str, conteudo: str) -> None:
    caminho = pasta / nome
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(conteudo, encoding="utf-8")


class CompararTest(unittest.TestCase):
    def comparar(self, a: Path, b: Path) -> tuple[int, str]:
        saida = io.StringIO()
        with redirect_stdout(saida):
            codigo = conferir.comparar(a, b, None)
        return codigo, saida.getvalue()

    def test_fotos_iguais_saem_com_zero(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d, "main"), Path(d, "pr")
            for pasta in (a, b):
                escrever(pasta, "t.csv", "plano,n\nmensal,10\nanual,5\n")
            codigo, relatorio = self.comparar(a, b)
        self.assertEqual(codigo, 0)
        self.assertIn("| Idênticos | 1 |", relatorio)

    def test_csv_aponta_soma_que_mudou(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d, "main"), Path(d, "pr")
            escrever(a, "t.csv", "plano,n\nmensal,10\nanual,5\n")
            escrever(b, "t.csv", "plano,n\nmensal,12\nanual,5\n")
            codigo, relatorio = self.comparar(a, b)
        self.assertEqual(codigo, 1)
        self.assertIn("soma de `n`: 15.0000 → 17.0000", relatorio)
        self.assertIn("1 células diferentes", relatorio)

    def test_csv_com_mesmo_conteudo_e_bytes_diferentes(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d, "main"), Path(d, "pr")
            escrever(a, "t.csv", "plano,n\nmensal,10\n")
            escrever(b, "t.csv", "plano,n\r\nmensal,10\r\n")
            _, relatorio = self.comparar(a, b)
        self.assertIn("mesmo conteúdo (bytes diferem)", relatorio)

    def test_json_aponta_chave_que_mudou(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d, "main"), Path(d, "pr")
            escrever(a, "r.json", json.dumps({"pagantes": 14753, "churn": {"2026": 0.066}}))
            escrever(b, "r.json", json.dumps({"pagantes": 14753, "churn": {"2026": 0.067}}))
            _, relatorio = self.comparar(a, b)
        self.assertIn("`churn.2026`: 0.066 → 0.067", relatorio)
        self.assertNotIn("pagantes", relatorio)

    def test_ruido_numerico_conta_como_equivalente(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d, "main"), Path(d, "pr")
            escrever(a, "r.json", json.dumps({"auc": 0.8465109346232214, "n": 14032}))
            escrever(b, "r.json", json.dumps({"auc": 0.8465109800879178, "n": 14032}))
            escrever(a, "t.csv", "x\n0.8465109346232214\n")
            escrever(b, "t.csv", "x\n0.8465109800879178\n")
            codigo, relatorio = self.comparar(a, b)
        self.assertEqual(codigo, 0)
        self.assertIn("| Equivalentes (só formato, metadados ou ruído numérico) | 2 |", relatorio)

    def test_arquivo_que_so_existe_de_um_lado(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d, "main"), Path(d, "pr")
            escrever(a, "velho.md", "x\n")
            escrever(b, "novo.md", "y\n")
            codigo, relatorio = self.comparar(a, b)
        self.assertEqual(codigo, 1)
        self.assertIn("- `velho.md`", relatorio)
        self.assertIn("- `novo.md`", relatorio)


class BrutosTest(unittest.TestCase):
    def test_detecta_bruto_alterado(self):
        with tempfile.TemporaryDirectory() as d:
            brutos = Path(d, "brutos")
            escrever(brutos, "usuarios.csv", "user_id\nu1\n")
            original = conferir.BRUTOS
            conferir.BRUTOS = brutos
            try:
                registro = Path(d, "brutos.json")
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(conferir.brutos(registro, None), 0)
                    self.assertEqual(conferir.brutos(None, registro), 0)
                escrever(brutos, "usuarios.csv", "user_id\nu2\n")
                saida = io.StringIO()
                with redirect_stdout(saida):
                    self.assertEqual(conferir.brutos(None, registro), 1)
            finally:
                conferir.BRUTOS = original
        self.assertIn("alterado: usuarios.csv", saida.getvalue())


class PrepararTest(unittest.TestCase):
    def test_copia_o_script_e_grava_os_brutos(self):
        with tempfile.TemporaryDirectory() as d:
            brutos = Path(d, "brutos")
            escrever(brutos, "usuarios.csv", "user_id\nu1\n")
            original = conferir.BRUTOS
            conferir.BRUTOS = brutos
            try:
                pasta = Path(d, "revisao", "pr-31-abc1234")
                with redirect_stdout(io.StringIO()):
                    self.assertEqual(conferir.preparar(pasta), 0)
                    self.assertEqual(conferir.preparar(pasta), 2)  # não reaproveita pasta
            finally:
                conferir.BRUTOS = original
            self.assertTrue((pasta / "conferir_saidas.py").is_file())
            self.assertIn("usuarios.csv", (pasta / "brutos.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
