import argparse
from pathlib import Path
import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
from estoque import Estoque

class Tela:
    def __init__(self, root, estoque, teste):
        self.root, self.estoque, self.teste = root, estoque, teste
        root.title("Controle de estoque")
        root.geometry("850x495")
        root.minsize(695,440)
        root.configure(background="#fff4f8")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TFrame", background="#fff4f8")
        style.configure("TLabel", background="#fff4f8", foreground="#43172b", font=("Arial",11))
        style.configure("Titulo.TLabel", font=("Arial",20,"bold"))
        style.configure("TButton", font=("Arial",10), padding=6)
        self.timer = None
        self.autenticado = False
        self.app = ttk.Frame(root,padding=18)
        self.app.pack(fill="both",expand=True)
        root.bind_all("<KeyPress>", self.atividade, add="+")
        root.bind_all("<ButtonPress>", self.atividade, add="+")
        root.after(30,self.login)

    def atividade(self,event=None):
        if self.autenticado:
            if self.timer is not None:
                self.root.after_cancel(self.timer)
            self.timer = self.root.after(600000,self.bloquear)

    def bloquear(self):
        self.autenticado = False
        self.timer = None
        for item in self.app.winfo_children():
            item.destroy()
        for child in self.root.winfo_children():
            if isinstance(child,tk.Toplevel):
                child.destroy()
        self.login()

    def login(self):
        title = "Acesso ao estoque"
        while not self.autenticado:
            primeira = not self.estoque.tem_senha()
            senha = simpledialog.askstring(title,
                "Crie uma senha local com pelo menos 10 caracteres:" if primeira else "Senha local:",
                parent=self.root,show="*")
            if senha is None:
                self.root.destroy()
                return
            if primeira:
                conf = simpledialog.askstring(title,"Repita a senha:",parent=self.root,show="*")
                if senha != conf:
                    messagebox.showerror(title,"As duas senhas não conferem.",parent=self.root)
                    continue
                try:
                    self.estoque.criar_senha(senha)
                except ValueError as erro:
                    messagebox.showerror(title,str(erro),parent=self.root)
                    continue
                self.autenticado = True
            else:
                self.autenticado = self.estoque.autenticar(senha)
                if not self.autenticado:
                    messagebox.showerror(title,"Senha incorreta.",parent=self.root)
        self.mostrar()
        self.atividade()

    def mostrar(self):
        ttk.Label(self.app,text="Controle de estoque",style="Titulo.TLabel").pack(anchor="w")
        ttk.Label(self.app,text="Base de treinamento com peças de exemplo" if self.teste else
                  "Consulte peças e registre entradas ou retiradas.").pack(anchor="w",pady=(3,12))
        linha = ttk.Frame(self.app)
        linha.pack(fill="x",pady=(0,10))
        ttk.Label(linha,text="Buscar por SKU, modelo ou categoria:").pack(side="left")
        self.busca = ttk.Entry(linha)
        self.busca.pack(side="left",padx=8,expand=True,fill="x")
        self.busca.bind("<Return>",lambda e:self.atualizar())
        ttk.Button(linha,text="Buscar",command=self.atualizar).pack(side="left")
        self.repor = tk.BooleanVar()
        ttk.Checkbutton(self.app,text="Mostrar apenas itens para repor",variable=self.repor,
                        command=self.atualizar).pack(anchor="w")
        cols = ("SKU","Modelo","Categoria","Local","Saldo","Mínimo","Situação")
        self.lista = ttk.Treeview(self.app,columns=cols,show="headings",selectmode="browse")
        for nome,largura in zip(cols,(80,150,105,80,52,58,75)):
            self.lista.heading(nome,text=nome)
            self.lista.column(nome,width=largura,anchor="w")
        self.lista.pack(fill="both",expand=True,pady=7)
        self.lista.bind("<Return>",lambda e:self.movimentar())
        botoes = ttk.Frame(self.app)
        botoes.pack(fill="x")
        ttk.Button(botoes,text="Cadastrar peça",command=self.cadastrar).pack(side="left")
        ttk.Button(botoes,text="Registrar movimentação",command=self.movimentar).pack(side="left",padx=8)
        ttk.Button(botoes,text="Bloquear",command=self.bloquear).pack(side="right")
        self.status = tk.StringVar()
        ttk.Label(self.app,textvariable=self.status,wraplength=735).pack(anchor="w",pady=(10,0))
        self.atualizar()
        self.busca.focus_set()

    def atualizar(self):
        self.lista.delete(*self.lista.get_children())
        dados = self.estoque.buscar(self.busca.get(),self.repor.get())
        for linha in dados:
            self.lista.insert("","end",iid=linha[0],values=(*linha,"Repor" if linha[4]<=linha[5] else "Disponível"))
        self.status.set(f"{len(dados)} peça(s) encontrada(s)." if dados else "Nenhuma peça encontrada.")

    def dialogo(self,titulo,campos,acao):
        box = tk.Toplevel(self.root)
        box.title(titulo)
        box.transient(self.root)
        box.grab_set()
        area = ttk.Frame(box,padding=18)
        area.pack(fill="both",expand=True)
        controles = []
        for i,(campo,opcao) in enumerate(campos):
            ttk.Label(area,text=campo).grid(row=i,column=0,sticky="w",pady=4)
            if isinstance(opcao,tuple):
                entry = ttk.Combobox(area,values=opcao,state="readonly")
                entry.current(0)
            else:
                entry = ttk.Entry(area)
                entry.insert(0,opcao)
            entry.grid(row=i,column=1,padx=(8,0),pady=4)
            controles.append(entry)
        msg = tk.StringVar()
        ttk.Label(area,textvariable=msg,wraplength=325).grid(row=len(campos),columnspan=2,sticky="w")
        confirmado = False
        def salvar(event=None):
            nonlocal confirmado
            if confirmado:
                return
            try:
                resultado = acao([campo.get() for campo in controles])
            except (ValueError,TypeError) as err:
                msg.set(str(err))
                return
            confirmado = True
            box.destroy()
            if self.autenticado:
                self.atualizar()
                self.status.set(resultado)
                self.busca.focus_set()
        ttk.Button(area,text="Confirmar",command=salvar).grid(row=len(campos)+1,column=0,sticky="w",pady=(12,0))
        ttk.Button(area,text="Cancelar",command=box.destroy).grid(row=len(campos)+1,column=1,sticky="e",pady=(12,0))
        box.bind("<Return>",salvar)
        box.bind("<Escape>",lambda e:box.destroy())
        controles[0].focus_set()

    def cadastrar(self):
        def acao(a):
            try:
                saldo,minimo = int(a[4]),int(a[5])
            except ValueError:
                raise ValueError("Use números inteiros em Saldo e Mínimo.") from None
            self.estoque.cadastrar(*a[:4],saldo,minimo)
            self.busca.delete(0,"end")
            self.repor.set(False)
            return f"Peça {a[0].strip().upper()} cadastrada."
        self.dialogo("Cadastrar peça",[(k,v) for k,v in
            zip(("SKU","Modelo","Categoria","Local","Saldo inicial","Mínimo"),("","","","","0","0"))],acao)

    def movimentar(self):
        sel = self.lista.selection()
        if not sel:
            self.status.set("Selecione uma peça na lista antes de registrar.")
            self.lista.focus_set()
            return
        sku = sel[0]
        def acao(a):
            try:
                q = int(a[1])
            except ValueError:
                raise ValueError("Use um número inteiro em Quantidade.") from None
            saldo,alerta = self.estoque.mover(sku,a[0],q)
            return f"{a[0]} registrada. Saldo de {sku}: {saldo}." + (" Repor: saldo no nível mínimo ou abaixo." if alerta else "")
        self.dialogo(f"Movimentação de {sku}",[("Tipo",("Saída","Entrada")),("Quantidade","")],acao)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exemplo",action="store_true")
    args = parser.parse_args()
    pasta = Path(__file__).resolve().parent
    db = Estoque(pasta / ("estoque_teste.sqlite3" if args.exemplo else "estoque.sqlite3"))
    if args.exemplo and not db.buscar():
        db.cadastrar("EX-001","Argola lisa","Argola","Gaveta A",10,3)
        db.cadastrar("EX-002","Labret reto","Labret","Gaveta B",7,2)
        db.cadastrar("EX-003","Barbell curvo","Barbell","Gaveta C",4,4)
    root = tk.Tk()
    Tela(root,db,args.exemplo)
    root.mainloop()

if __name__ == "__main__":
    main()

