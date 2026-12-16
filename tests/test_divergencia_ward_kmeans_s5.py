"""Regras da comparação Ward × K-Means que sustentam a tabela cruzada da issue #17."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from divergencia_ward_kmeans_s5 import alinhar, ari_da_tabela


def tabela(a, b, k):
    return pd.crosstab(a, b).reindex(index=range(k), columns=range(k), fill_value=0).to_numpy()


class DivergenciaWardKmeansTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.a = rng.integers(0, 4, 500)
        # 80% concordam com `a` sob outra numeração; 20% caem em grupo sorteado.
        self.b = np.where(rng.random(500) < .8, (self.a + 1) % 4, rng.integers(0, 4, 500))

    def test_ari_da_tabela_igual_ao_sklearn(self):
        self.assertAlmostEqual(ari_da_tabela(tabela(self.a, self.b, 4)),
                               adjusted_rand_score(self.a, self.b), places=12)

    def test_ari_extremos(self):
        self.assertAlmostEqual(ari_da_tabela(tabela(self.a, self.a, 4)), 1.0, places=12)
        # Tabela uniforme: perto de 0, não exatamente 0 numa amostra finita; confere com o sklearn.
        a, b = np.repeat([0, 0, 1, 1], 25), np.repeat([0, 1, 0, 1], 25)
        self.assertAlmostEqual(ari_da_tabela(tabela(a, b, 2)), adjusted_rand_score(a, b), places=12)
        self.assertLess(abs(ari_da_tabela(tabela(a, b, 2))), .02)

    def test_alinhar_recupera_a_numeracao(self):
        alinhado = alinhar(self.a, self.b, 4)
        concordam = self.b == (self.a + 1) % 4
        self.assertTrue(np.array_equal(alinhado[concordam], self.a[concordam]))

    def test_alinhar_nao_muda_a_particao(self):
        alinhado = alinhar(self.a, self.b, 4)
        self.assertAlmostEqual(adjusted_rand_score(self.a, alinhado),
                               adjusted_rand_score(self.a, self.b), places=12)
        self.assertEqual(sorted(np.bincount(alinhado)), sorted(np.bincount(self.b)))

    def test_alinhar_grupo_ausente(self):
        # Um grupo do Ward sem ninguém não pode quebrar o mapa nem criar rótulo fora de 0..k-1.
        alinhado = alinhar(np.array([0, 0, 1, 1, 2, 3]), np.array([2, 2, 0, 0, 0, 1]), 4)
        self.assertTrue(set(alinhado) <= set(range(4)))
        self.assertEqual(alinhado[:2].tolist(), [0, 0])


if __name__ == "__main__":
    unittest.main()
