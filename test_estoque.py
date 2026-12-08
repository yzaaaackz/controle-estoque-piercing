import tempfile
import unittest
from pathlib import Path
from estoque import Estoque

class TestEstoque(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db = Estoque(Path(self.temp.name) / "teste.db")
        self.db.cadastrar("ex-001","Argola lisa","Argola","Gaveta A",10,3)

    def test_busca_localizacao_e_filtro(self):
        self.assertEqual(self.db.buscar("ex-001")[0][3:5],("Gaveta A",10))
        self.assertEqual(self.db.buscar("argola")[0][0],"EX-001")
        self.assertEqual(self.db.buscar(somente_repor=True),[])

    def test_saida_dispara_alerta_e_grava_movimento(self):
        self.assertEqual(self.db.mover("EX-001","Saída",7),(3,True))
        self.assertEqual(self.db.buscar(somente_repor=True)[0][4],3)
        with self.db.conectar() as db:
            self.assertEqual(db.execute("SELECT tipo,quantidade FROM movimento").fetchall(),[("Saída",7)])

    def test_rejeita_saldo_negativo_sem_alterar_historico(self):
        with self.assertRaises(ValueError):
            self.db.mover("EX-001","Saída",11)
        self.assertEqual(self.db.buscar()[0][4],10)
        with self.db.conectar() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM movimento").fetchone()[0],0)

    def test_entrada_e_validacao(self):
        self.assertEqual(self.db.mover("EX-001","Entrada",2),(12,False))
        for valor in (0,-1,2.5):
            with self.assertRaises(ValueError):
                self.db.mover("EX-001","Entrada",valor)

    def test_sku_unico(self):
        with self.assertRaises(ValueError):
            self.db.cadastrar("EX-001","Outra","Argola","Gaveta A",5,1)

    def test_senha_com_hash(self):
        self.db.criar_senha("senha de teste 123")
        self.assertTrue(self.db.autenticar("senha de teste 123"))
        self.assertFalse(self.db.autenticar("senha inválida"))
        with self.db.conectar() as db:
            salt,hash_ = db.execute("SELECT salt,senha FROM acesso").fetchone()
            self.assertEqual(len(salt),16)
            self.assertNotIn(b"senha de teste 123",hash_)

if __name__ == "__main__":
    unittest.main()


