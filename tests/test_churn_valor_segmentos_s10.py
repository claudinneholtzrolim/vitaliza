import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from churn_valor_segmentos_s10 import conciliar_setembro, relatorio, resumir_carteira


class CoortesFinanceirasTest(unittest.TestCase):
    def setUp(self):
        # Dados sintéticos. Uma pessoa em cada segmento, sem relação com o data room.
        self.segmentos = pd.DataFrame({"user_id": ["a", "b", "c", "d"],
            "segmento": [0, 1, 2, 3], "renovacao_desligada_retrato": [1, 0, 0, 0],
            "receita_liquida_mensal_equivalente_proxy": [20., 30., 35., 40.]})
        self.valor = pd.DataFrame({"user_id": ["d", "a", "c", "b"],
            "renovacao_desligada_retrato": [0, 1, 0, 0],
            "bruto_equivalente_mes": [41., 21., 36., 31.],
            "liquido_equivalente_mes": [40., 20., 35., 30.],
            "custo_servir_mes": [4.2] * 4,
            "contribuicao_equivalente_mes": [35.8, 15.8, 30.8, 25.8]})

    def test_join_independe_da_ordem_e_preserva_ponte_financeira(self):
        t = resumir_carteira(self.segmentos, self.valor)
        self.assertAlmostEqual(t.contribuicao_equivalente_mes.sum(), 108.2)
        self.assertAlmostEqual(t.participacao_contribuicao_pct.sum(), 100)
        self.assertEqual(t.renovacao_desligada_pct.tolist(), [100, 0, 0, 0])
        self.assertTrue(t.churn_setembro_pct.isna().all())

    def test_coorte_inicial_inclui_saida_sem_segmento_e_retorno_ao_corte(self):
        painel = pd.DataFrame({"user_id": ["a", "b", "e", "a"],
            "mes": ["2026-09", "2026-09", "2026-09", "2026-08"],
            "saiu_mes": [True, False, True, False]})
        s = conciliar_setembro(painel, self.segmentos)
        self.assertEqual(s["pagantes_inicio_setembro"], 3)
        self.assertEqual(s["expiracoes_setembro"], 2)
        self.assertEqual(s["expiracoes_sem_segmento_no_corte"], 1)
        self.assertEqual(s["expiracoes_presentes_no_corte"], 1)
        self.assertEqual(s["pagantes_corte_fora_coorte_inicial"], 2)
        self.assertAlmostEqual(s["churn_setembro_pct"], 200 / 3)
        self.assertFalse(s["churn_por_segmento_disponivel"])
        texto = relatorio(resumir_carteira(self.segmentos, self.valor), s)
        self.assertIn("taxa de churn por segmento fica sem preenchimento", texto)

    def test_rejeita_cobertura_incompleta_chaves_duplicadas_e_rotulo_invalido(self):
        for segmentos in [self.segmentos.iloc[:-1],
                          pd.concat([self.segmentos, self.segmentos.iloc[:1]]),
                          self.segmentos.assign(segmento=[0, 1, 2, 4])]:
            with self.assertRaises(ValueError):
                resumir_carteira(segmentos, self.valor)

    def test_rejeita_financas_e_renovacao_de_execucoes_diferentes(self):
        for valor in [self.valor.assign(liquido_equivalente_mes=[41, 20, 35, 30]),
                      self.valor.assign(contribuicao_equivalente_mes=[0] * 4),
                      self.valor.assign(renovacao_desligada_retrato=[1, 1, 0, 0]),
                      self.valor.assign(bruto_equivalente_mes=[float("nan")] * 4)]:
            with self.assertRaises(ValueError):
                resumir_carteira(self.segmentos, valor)

    def test_rejeita_denominador_duplicado_ou_inexistente(self):
        for painel in [pd.DataFrame({"user_id": ["a", "a"],
                                    "mes": ["2026-09"] * 2, "saiu_mes": [0, 1]}),
                       pd.DataFrame({"user_id": ["a"], "mes": ["2026-08"], "saiu_mes": [0]})]:
            with self.assertRaises(ValueError):
                conciliar_setembro(painel, self.segmentos)


if __name__ == "__main__":
    unittest.main()
