from pathlib import Path
import sys
import unittest

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from modelo_renovacao_s10 import metricas, renovacao_desligada


class ModeloRenovacaoTests(unittest.TestCase):
    def test_reconstroi_estado_do_periodo_ate_antes_do_corte(self):
        quadro = pd.DataFrame({
            "user_id": [1, 2, 3, 4, 5, 6],
            "inicio_ts": pd.to_datetime(["2026-07-01"] * 6),
        }, index=[11, 13, 15, 17, 19, 21])
        eventos = pd.DataFrame([
            (1, "2026-07-10", "renovacao_automatica_desligada"),
            (1, "2026-08-01", "renovacao_automatica_religada"),
            (2, "2026-07-11", "renovacao_automatica_religada"),
            (2, "2026-07-10", "renovacao_automatica_desligada"),
            (3, "2026-06-30", "renovacao_automatica_desligada"),
            (4, "2026-07-09", "cancelamento_web"),
            (4, "2026-07-10", "periodo_carencia"),
            (6, "2026-08-02", "renovacao_automatica_desligada"),
        ], columns=["user_id", "ts", "evento"])
        eventos["ts"] = pd.to_datetime(eventos.ts)
        resultado = renovacao_desligada(quadro, eventos, pd.Timestamp("2026-08-01"))

        self.assertEqual(resultado.index.tolist(), quadro.index.tolist())
        self.assertEqual(resultado.tolist(), [True, False, False, True, False, False])

    def test_matriz_e_alerta_no_limiar(self):
        resultado = metricas([True, True, False, False], [.5, .1, .9, .2], .5)

        self.assertEqual(resultado["matriz_confusao"], dict(vp=1, fp=1, fn=1, vn=1))
        self.assertEqual(resultado["precisao"], .5)
        self.assertEqual(resultado["recall"], .5)

    def test_metricas_indefinidas_num_estrato_sem_positivos(self):
        resultado = metricas([False], [.1], .5)

        self.assertIsNone(resultado["auc"])
        self.assertIsNone(resultado["precisao"])
        self.assertIsNone(resultado["recall"])
        self.assertEqual(resultado["matriz_confusao"]["vn"], 1)


if __name__ == "__main__":
    unittest.main()
