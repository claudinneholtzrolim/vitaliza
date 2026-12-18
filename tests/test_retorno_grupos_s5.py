import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import retorno_grupos_s5 as r  # noqa: E402


class RetornoTest(unittest.TestCase):
    def setUp(self):
        # Dados sintéticos: 10 pessoas por grupo, sem relação com o data room.
        grupos = np.repeat(r.GRUPOS, 10)
        self.f = pd.DataFrame({"grupo": grupos, "plano": ["anual"] * len(grupos)})
        self.valor = pd.Series(20.0, index=self.f.index)
        self.contagem = self.f.grupo.value_counts().reindex(r.GRUPOS)
        self.efeito = {a: {"zero": 0.0, "30 dias": 1.0, "52 dias": 2.0} for a in ["desafio", "cupom", "whatsapp", "atendimento"]}

    def test_custo_do_atendimento_e_total(self):
        t = r.acoes(self.contagem, self.f, self.valor, self.efeito, 7 / 142).set_index("acao")
        esperado = 400 + 150 * (18 + 0.02 + 7 / 142 * 25)
        self.assertAlmostEqual(t.loc["atendimento", "custo_fixo"], esperado)
        soma = t.loc[["desafio", "whatsapp", "atendimento"], "custo_fixo"].sum()
        self.assertAlmostEqual(t.loc["total sem o cupom", "custo_fixo"], soma)
        self.assertAlmostEqual(t.loc["total sem o cupom", "resultado_zero"], -soma)

    def test_teto_conta_mes_gratis_de_todos(self):
        t = r.acoes(self.contagem, self.f, self.valor, self.efeito, 7 / 142)
        teto = r.teto(t, 7 / 142).set_index("item").valor
        total = t.set_index("acao").loc["total sem o cupom", "custo_fixo"]
        self.assertAlmostEqual(teto.iloc[0], total + 150 * 25 * (1 - 7 / 142))

    def test_payback_respeita_o_horizonte_de_cada_acao(self):
        # 1.292,30 por mês nos 3 primeiros meses e 211,50 do 4º ao 12º (revisão de John no #51).
        fluxos = [(1080.80, 3), (211.50, 12)]
        self.assertAlmostEqual(r.payback(4720.68, fluxos), 3 + (4720.68 - 3 * 1292.30) / 211.50, places=6)
        self.assertAlmostEqual(r.payback(446.92, [(1080.80, 3)]), 446.92 / 1080.80)
        self.assertTrue(np.isnan(r.payback(5000, [(100, 3)])))

    def test_wilson(self):
        inf, sup = r.wilson(50, 100)
        self.assertAlmostEqual(inf, 40.38, places=2)
        self.assertAlmostEqual(sup, 59.62, places=2)


@unittest.skipUnless((r.BRUTOS / "usuarios.csv").exists() and r.VALOR.exists(), "precisa do data room e da reprodução da S5")
class RetornoComDadosTest(unittest.TestCase):
    def test_pagantes_e_total(self):
        usuarios, eventos, periodos, uso = r.carregar_base()
        f, limiar, pontuar = r.grupos_de_risco(eventos, periodos, uso)
        self.assertEqual(len(f), 14_753)
        ganhos, sem_contato = r.ganhos_agosto(eventos, periodos, uso, pontuar, limiar)
        self.assertEqual((sem_contato["religaram"], sem_contato["anuais_no_controle"]), (7, 142))
        valor = f[["user_id"]].merge(pd.read_csv(r.VALOR, usecols=["user_id", "contribuicao_equivalente_mes"]),
                                     on="user_id", how="left").contribuicao_equivalente_mes
        valor.index = f.index
        t = r.acoes(f.grupo.value_counts().reindex(r.GRUPOS), f, valor, r.efeitos(ganhos), sem_contato["taxa"])
        self.assertAlmostEqual(t.set_index("acao").loc["total sem o cupom", "custo_fixo"], 4720.68, places=2)


if __name__ == "__main__":
    unittest.main()
