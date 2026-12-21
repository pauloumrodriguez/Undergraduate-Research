import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from etapa4_restaura_maiusculas import apaga, aplica_correcoes, confere, restaura, valida


def estraga(s):
    """Como o site mostra: UTF-8 lido como cp1252, sem o segundo byte das maiusculas."""
    return apaga(s.encode("utf-8").decode("latin-1")).replace("\xa0", " ")


class Testes(unittest.TestCase):
    def volta(self, certo, titulo):
        self.assertEqual(restaura(estraga(certo), titulo), (certo, []))

    def test_palavra_simples_e_duas_letras(self):
        self.volta("MÉTODO DE PERFURAÇÃO. O método é útil.", "Método de perfuração")

    def test_colada_na_frase_seguinte(self):
        self.volta("MÉTODO PARA POÇOA presente invenção", "MÉTODO PARA POÇO")
        self.volta("MÉTODO PARA POÇOMétodos e", "MÉTODO PARA POÇO")

    def test_sem_par_fica_marcado_com_sugestao(self):
        t, r = restaura(estraga("VÁLVULA é boa"), "LIVRO DE CÓDIGOS", {"VÁLVULA"})
        self.assertEqual(t, "V□LVULA é boa")
        self.assertEqual(r[0][:2], ("V□LVULA", ["VÁLVULA"]))

    def test_dois_candidatos_nao_adivinha(self):
        t, r = restaura(estraga("AVÓ é"), "AVÓ E AVÔ")
        self.assertEqual((t, r[0][1]), ("AV□ é", ["AVÓ", "AVÔ"]))

    def test_a_craseado(self):
        self.volta("igual à lama e às contas, similar àquela dita", "X")

    def test_a_craseado_antes_de_minuscula_acentuada(self):
        self.assertEqual(restaura("fluidos reativos Ã Ã¡gua, Ã³leo", "FLUIDO")[0], "fluidos reativos à água, óleo")

    def test_frase_que_comeca_com_maiuscula_perdida(self):
        for s in ("é bom. É descrito um tubo", "MÉTODO.É descrito é", "É provido, é"):
            t, r = restaura(estraga(s), "MÉTODO")
            self.assertIn("□ ", t)
            self.assertEqual(len(r), 1)

    def test_letra_isolada_nao_usa_o_titulo(self):
        t, r = restaura(estraga("base. É descrito, é"), "RESISTENTE À ÁGUA")
        self.assertEqual(t, "base. □ descrito, é")
        self.assertEqual(len(r), 1)

    def test_texto_sem_perda_nao_muda(self):
        self.assertEqual(restaura("tubo de aço", "AÇO"), ("tubo de aço", []))

    def test_aplica_correcoes(self):
        self.assertEqual(aplica_correcoes("M□TODO. □ bom, M□TODO", [("M□TODO", "MÉTODO"), ("□", "É"), ("M□TODO", "")]),
                         "MÉTODO. É bom, M□TODO")
        for ruim in ([("POÇO", "POÇO")], [("M□TODO", "METODO")], [], [("M□TODO", "MÉTODO")] * 2):
            with self.assertRaises(ValueError):
                aplica_correcoes("um M□TODO", ruim)

    def test_valida(self):
        self.assertTrue(valida("□s", "Às"))
        self.assertFalse(valida("M□TODO", "MÉTODOS"))
        self.assertFalse(valida("M□TODO", "NÉTODO"))

    def test_confere(self):
        self.assertEqual(confere("POÇO É", "POÇO □"), (1, 0, 1))
        self.assertEqual(confere("POÇO", "POÃO"), (0, 1, 0))


if __name__ == "__main__":
    unittest.main()
