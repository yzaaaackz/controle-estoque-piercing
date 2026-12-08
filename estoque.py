from contextlib import contextmanager
import hashlib
import hmac
import secrets
import sqlite3

class Estoque:
    def __init__(self, caminho):
        self.caminho = caminho
        with self.conectar() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS joia (
              sku TEXT PRIMARY KEY, modelo TEXT NOT NULL, categoria TEXT NOT NULL,
              local TEXT NOT NULL, saldo INTEGER NOT NULL CHECK(saldo >= 0),
              minimo INTEGER NOT NULL CHECK(minimo >= 0));
            CREATE TABLE IF NOT EXISTS movimento (
              id INTEGER PRIMARY KEY, sku TEXT NOT NULL REFERENCES joia(sku),
              tipo TEXT NOT NULL CHECK(tipo IN ('Entrada','Saída')),
              quantidade INTEGER NOT NULL CHECK(quantidade > 0),
              data_hora TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS acesso (
              id INTEGER PRIMARY KEY CHECK(id = 1), salt BLOB NOT NULL, senha BLOB NOT NULL);
            """)

    @contextmanager
    def conectar(self):
        db = sqlite3.connect(self.caminho)
        try:
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def hash_senha(senha, salt):
        return hashlib.scrypt(senha.encode(), salt=salt, n=32768, r=8, p=1, maxmem=64*1024*1024)

    def tem_senha(self):
        with self.conectar() as db:
            return bool(db.execute("SELECT 1 FROM acesso WHERE id = 1").fetchone())

    def criar_senha(self, senha):
        if len(senha) < 10:
            raise ValueError("Use pelo menos 10 caracteres.")
        salt = secrets.token_bytes(16)
        with self.conectar() as db:
            db.execute("INSERT INTO acesso VALUES (1,?,?)",(salt,self.hash_senha(senha,salt)))

    def autenticar(self, senha):
        with self.conectar() as db:
            row = db.execute("SELECT salt, senha FROM acesso WHERE id = 1").fetchone()
        return bool(row and hmac.compare_digest(row[1],self.hash_senha(senha,row[0])))

    def cadastrar(self, sku, modelo, categoria, local, saldo, minimo):
        sku, modelo, categoria, local = map(str.strip,(sku,modelo,categoria,local))
        if not all((sku,modelo,categoria,local)):
            raise ValueError("Preencha SKU, modelo, categoria e local.")
        if type(saldo) is not int or type(minimo) is not int or min(saldo,minimo) < 0:
            raise ValueError("Saldo e mínimo devem ser inteiros a partir de zero.")
        try:
            with self.conectar() as db:
                db.execute("INSERT INTO joia VALUES (?,?,?,?,?,?)",(sku.upper(),modelo,categoria,local,saldo,minimo))
        except sqlite3.IntegrityError as exc:
            raise ValueError("Já existe uma peça com esse SKU.") from exc

    def buscar(self, termo="", somente_repor=False):
        termo = ("%" + termo.strip().lower() + "%")
        with self.conectar() as db:
            return db.execute("""SELECT * FROM joia
                WHERE (LOWER(sku) LIKE ? OR LOWER(modelo) LIKE ? OR LOWER(categoria) LIKE ?)
                  AND (? = 0 OR saldo <= minimo) ORDER BY sku""",
                (termo,termo,termo,int(somente_repor))).fetchall()

    def mover(self, sku, tipo, quantidade):
        if tipo not in ("Entrada","Saída"):
            raise ValueError("Escolha Entrada ou Saída.")
        if type(quantidade) is not int or quantidade <= 0:
            raise ValueError("Informe uma quantidade inteira maior que zero.")
        with self.conectar() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT saldo,minimo FROM joia WHERE sku = ?",(sku,)).fetchone()
            if row is None:
                raise ValueError("Peça não localizada.")
            saldo = row[0] + (quantidade if tipo == "Entrada" else -quantidade)
            if saldo < 0:
                raise ValueError(f"Saldo insuficiente: {row[0]} unidade(s) disponível(is).")
            db.execute("UPDATE joia SET saldo = ? WHERE sku = ?",(saldo,sku))
            db.execute("INSERT INTO movimento (sku,tipo,quantidade) VALUES (?,?,?)",(sku,tipo,quantidade))
            return saldo, saldo <= row[1]

