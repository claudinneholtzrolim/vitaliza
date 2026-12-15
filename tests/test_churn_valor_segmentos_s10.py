import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from churn_valor_segmentos_s10 import conciliar_setembro, correspondencia, resumir_carteira, resumir_churn
from segmentacao_historica_s10 import PERFIL, perfis_equivalentes, variaveis_historicas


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
        self.assertNotIn("churn_setembro_pct", t)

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

    def test_churn_usa_o_rotulo_inicial_inclusive_para_saidas_e_retornos(self):
        coorte = pd.DataFrame({"user_id": ["a", "b", "c", "d", "e"], "saiu_mes": [1, 0, 0, 0, 1]})
        historicos = pd.DataFrame({"user_id": ["e", "a", "b", "c", "d"], "segmento": [0, 1, 0, 2, 3]})
        churn = resumir_churn(coorte, historicos)
        self.assertEqual(churn.pagantes_inicio.tolist(), [2, 1, 1, 1])
        self.assertEqual(churn.expiracoes.tolist(), [1, 1, 0, 0])
        self.assertEqual(churn.churn_setembro_pct.tolist(), [50, 100, 0, 0])
        matriz = correspondencia(historicos, self.segmentos)
        self.assertEqual(matriz.loc["Distantes", "Fora da carteira final"], 1)
        self.assertEqual(matriz.loc["Engajados em vídeo", "Distantes"], 1)
        with self.assertRaisesRegex(ValueError, "toda a coorte"):
            resumir_churn(coorte, historicos.iloc[1:])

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


class SegmentacaoHistoricaTest(unittest.TestCase):
    def test_usa_brasilia_e_exclui_setembro_antes_de_deduplicar(self):
        coorte = pd.DataFrame({"user_id": ["a", "b"], "tempo_assinatura_dias": [30, 25]})
        usuarios = pd.DataFrame({"user_id": ["a", "b"], "data_cadastro": ["2026-07-01", "2026-08-01"],
                                 "email": ["a@example.org", "b@example.org"]})
        treinos = pd.DataFrame({"user_id": ["a"] * 4, "atividade_id": [1, 2, 3, 4],
            "inicio": ["2026-08-31 23:59:00", "2026-09-01 03:01:00",
                       "2026-09-01 02:55:00", "2026-09-01 00:00:00"],
            "origem": ["app", "garmin", "garmin", "app"], "tipo": ["forca", "forca", "run", "yoga"],
            "duracao_min": [20, 20, 40, 30], "distancia_km": [float("nan")] * 4,
            "ritmo_min_km": [float("nan")] * 4})
        posts = pd.DataFrame({"user_id": ["a", "a"],
                              "data_hora": ["2026-09-01T02:59:00Z", "2026-09-01T03:00:00Z"]})
        amizades = pd.DataFrame({"seguido_id": ["a", "a"], "desde": ["2026-08-31", "2026-09-01"]})
        base, _, filtros = variaveis_historicas(coorte, usuarios, treinos, posts, amizades)
        self.assertEqual(base.treinos_90d.tolist(), [2, 0])
        self.assertEqual(base.dias_ativos_90d.tolist(), [1, 0])
        self.assertAlmostEqual(base.proporcao_video_90d.iloc[0], .5)
        self.assertEqual(base.posts_90d.tolist(), [1, 0])
        self.assertEqual(base.seguidores_corte.tolist(), [1, 0])
        self.assertEqual(base.dias_desde_ultimo_treino_2026.iloc[1], 243)
        self.assertEqual(filtros["fora_corte"], 2)
        self.assertEqual(filtros["copias_app_removidas"], 0)

    def test_identifica_perfis_sem_depender_do_rotulo_do_kmeans(self):
        perfil = pd.DataFrame([[.29, .18, 350], [.32, .25, 38], [.02, .23, 310], [.27, .86, 320]],
                              columns=PERFIL, index=[1, 0, 3, 2])
        self.assertEqual(perfis_equivalentes(perfil), {3: 0, 2: 1, 1: 2, 0: 3})


if __name__ == "__main__":
    unittest.main()
