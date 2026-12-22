"""Editor gráfico das traduções: busca, edita, salva e gera a ROM."""
import importlib
import tkinter as tk
from tkinter import messagebox, ttk

import compilar
import fonte
import textos

PASTA = textos.RAIZ / "Textos" / "pt"


class Editor(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Pirates! Gold em português - editor de textos")
        self.geometry("1100x680")
        if not textos.ORIGINAL.exists():
            messagebox.showerror("ROM não encontrada",
                                 f"Coloque a ROM original em:\n{textos.ORIGINAL}")
            raise SystemExit(1)
        self.original = textos.extrair(textos.ORIGINAL.read_bytes())
        # arquivo -> {chave: tradução como está escrita no arquivo}
        self.arquivos = {}
        self.onde = {}
        for arquivo in sorted(PASTA.glob("*.txt")):
            linhas = arquivo.read_text(encoding="utf-8").split("\n")
            itens = dict(linha.split("|", 1) for linha in linhas if linha)
            self.arquivos[arquivo] = itens
            self.onde.update(dict.fromkeys(itens, arquivo))
        self.atual = None

        topo = ttk.Frame(self, padding=8)
        topo.pack(fill="x")
        ttk.Label(topo, text="Buscar:").pack(side="left")
        self.busca = tk.StringVar()
        self.busca.trace_add("write", lambda *_: self.listar())
        ttk.Entry(topo, textvariable=self.busca, width=40).pack(side="left", padx=8)
        ttk.Button(topo, text="Gerar ROM", command=self.gerar).pack(side="right")
        ttk.Button(topo, text="Salvar (Ctrl+S)", command=self.salvar).pack(side="right", padx=8)

        meio = ttk.Frame(self, padding=(8, 0))
        meio.pack(fill="both", expand=True)
        self.tabela = ttk.Treeview(meio, columns=("chave", "en", "pt"), show="headings",
                                   selectmode="browse")
        for coluna, titulo, largura in (("chave", "Chave", 70), ("en", "Inglês", 480),
                                        ("pt", "Português", 480)):
            self.tabela.heading(coluna, text=titulo)
            self.tabela.column(coluna, width=largura, stretch=coluna != "chave")
        barra = ttk.Scrollbar(meio, command=self.tabela.yview)
        self.tabela.configure(yscrollcommand=barra.set)
        self.tabela.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        self.tabela.bind("<<TreeviewSelect>>", self.selecionar)

        baixo = ttk.Frame(self, padding=8)
        baixo.pack(fill="x")
        ttk.Label(baixo, text="Original").pack(anchor="w")
        self.caixa_en = tk.Text(baixo, height=4, wrap="word", state="disabled")
        self.caixa_en.pack(fill="x")
        ttk.Label(baixo, text=r"Tradução (\r quebra a linha; mantenha %s, %d, %n e $1 na mesma ordem)"
                  ).pack(anchor="w", pady=(8, 0))
        self.caixa_pt = tk.Text(baixo, height=4, wrap="word", undo=True)
        self.caixa_pt.pack(fill="x")
        self.aviso = ttk.Label(baixo, foreground="#a00")
        self.aviso.pack(anchor="w")

        self.bind("<Control-s>", lambda _: self.salvar())
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        self.alterado = False
        self.listar()

    def texto_pt(self, chave):
        return self.arquivos[self.onde[chave]][chave]

    def aplicar(self):
        """Leva o que está na caixa para a memória, se for válido."""
        if self.atual is None:
            return True
        novo = self.caixa_pt.get("1.0", "end-1c").replace("\n", "\\r")
        if novo == self.texto_pt(self.atual):
            return True
        try:
            fonte.codificar(novo.replace("\\r", "\r").replace("\\n", "\n").replace("\\xD1", "-"))
            a = compilar.CODIGOS.findall(self.original[self.atual])
            if a != compilar.CODIGOS.findall(novo):
                raise ValueError(f"Os códigos precisam ser, nesta ordem: {' '.join(a) or 'nenhum'}")
        except ValueError as erro:
            self.aviso.config(text=str(erro))
            return False
        self.arquivos[self.onde[self.atual]][self.atual] = novo
        if self.tabela.exists(self.atual):
            self.tabela.set(self.atual, "pt", novo)
        self.alterado = True
        return True

    def listar(self):
        if not self.aplicar():
            return
        termo = self.busca.get().lower()
        self.tabela.delete(*self.tabela.get_children())
        for chave, en in self.original.items():
            pt = self.texto_pt(chave)
            if termo in f"{chave} {en} {pt}".lower():
                self.tabela.insert("", "end", iid=chave, values=(chave, en, pt))

    def selecionar(self, _):
        escolha = self.tabela.selection()
        if not escolha or escolha[0] == self.atual:
            return
        if not self.aplicar():  # não deixa sair de um texto inválido
            if self.tabela.exists(self.atual):
                self.tabela.selection_set(self.atual)
            return
        self.atual = escolha[0]
        self.aviso.config(text="")
        self.caixa_en.config(state="normal")
        self.caixa_en.delete("1.0", "end")
        self.caixa_en.insert("1.0", self.original[self.atual])
        self.caixa_en.config(state="disabled")
        self.caixa_pt.delete("1.0", "end")
        self.caixa_pt.insert("1.0", self.texto_pt(self.atual))
        self.caixa_pt.edit_reset()

    def salvar(self):
        if not self.aplicar():
            return False
        for arquivo, itens in self.arquivos.items():
            arquivo.write_text("".join(f"{k}|{v}\n" for k, v in itens.items()),
                               encoding="utf-8", newline="\n")
        self.alterado = False
        self.aviso.config(text="")
        return True

    def gerar(self):
        if not self.salvar():
            return
        try:
            importlib.reload(compilar).montar()
        except Exception as erro:  # mostra qualquer falha da compilação
            messagebox.showerror("Não foi possível gerar a ROM", str(erro))
            return
        messagebox.showinfo("Pronto", f"ROM gerada em:\n{compilar.DESTINO}")

    def fechar(self):
        self.aplicar()
        if self.alterado:
            resposta = messagebox.askyesnocancel("Sair", "Salvar as alterações?")
            if resposta is None or (resposta and not self.salvar()):
                return
        self.destroy()


if __name__ == "__main__":
    Editor().mainloop()
