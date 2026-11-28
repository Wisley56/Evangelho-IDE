"""IDE gráfica da linguagem Evangelho (Tkinter, sem dependências externas).

Layout:
    ┌ menu ─────────────────────────────────────────────┐
    │ barra: ▶ Executar  ✔ Analisar  ⌫ Limpar   arquivo │
    ├───────────────────────────────────────────────────┤
    │ nº │ editor com realce de sintaxe                 │
    ├───────────────────────────────────────────────────┤
    │ [Saída] [Tokens] [AST] [Erros] [Símbolos]         │
    ├───────────────────────────────────────────────────┤
    │ status                                Ln x, Col y │
    └───────────────────────────────────────────────────┘
"""

import os
import random
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

import evangelho as ev
from evangelho.ast_printer import filhos, rotulo
from evangelho.builtins import NATIVAS, VERSICULOS
from evangelho.errors import ErroExecucao
from evangelho.interpreter import Interpretador

from .highlighter import realcar

# No .exe gerado pelo PyInstaller os arquivos ficam numa pasta temporária (sys._MEIPASS).
RAIZ = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PASTA_EXEMPLOS = os.path.join(RAIZ, "exemplos")

# ----------------------------------------------------------------- tema
COR = {
    "fundo": "#17141f",
    "painel": "#211d2c",
    "painel2": "#2a2538",
    "borda": "#3a3350",
    "texto": "#e9e5f2",
    "apagado": "#7d7594",
    "dourado": "#e8c35a",
    "roxo": "#b48cff",
    "ciano": "#6fd3e8",
    "verde": "#9fd67a",
    "laranja": "#f0a35e",
    "rosa": "#ff8fb1",
    "azul": "#82aaff",
    "vermelho": "#ff6b6b",
    "selecao": "#3d3560",
    "linha_atual": "#1f1b2a",
}

FONTE_CODIGO = ("Consolas", 12)
FONTE_UI = ("Segoe UI", 10)

MODELO = """genesis
// Bem-vindo à IDE Evangelho!  Pressione F5 para executar.

mandamento DOZE = 12;

parabola bem_aventurado(nome) {
    ressuscitar "Bem-aventurado " + nome + "!";
}

batizar discipulos = ["Pedro", "João", "Tiago"];
multiplicai i de 0 ate tamanho(discipulos) - 1 {
    pregar bem_aventurado(discipulos[i]);
}

pregar "Ao todo seriam " + DOZE + " apóstolos.";

// O Evangelho da liturgia de hoje (internet; funciona também offline)
pregar evangelho_do_dia();
apocalipse
"""


class EditorComLinhas(tk.Frame):
    """Text com numeração de linhas à esquerda."""

    def __init__(self, master):
        super().__init__(master, bg=COR["fundo"])
        self.numeros = tk.Canvas(self, width=48, bg=COR["painel"], highlightthickness=0, bd=0)
        self.numeros.pack(side="left", fill="y")
        self.texto = tk.Text(
            self, wrap="none", undo=True, font=FONTE_CODIGO, bg=COR["fundo"], fg=COR["texto"],
            insertbackground=COR["dourado"], selectbackground=COR["selecao"], bd=0,
            padx=10, pady=6, highlightthickness=0, tabs=("1c",))
        rolagem_v = ttk.Scrollbar(self, orient="vertical", command=self._rolar)
        rolagem_h = ttk.Scrollbar(self, orient="horizontal", command=self.texto.xview)
        self.texto.configure(yscrollcommand=lambda *a: (rolagem_v.set(*a), self.desenhar_numeros()),
                             xscrollcommand=rolagem_h.set)
        rolagem_v.pack(side="right", fill="y")
        rolagem_h.pack(side="bottom", fill="x")
        self.texto.pack(side="left", fill="both", expand=True)
        self.linhas_erro = set()

    def _rolar(self, *args):
        self.texto.yview(*args)
        self.desenhar_numeros()

    def desenhar_numeros(self):
        c = self.numeros
        c.delete("all")
        atual = int(self.texto.index("insert").split(".")[0])
        i = self.texto.index("@0,0")
        while True:
            info = self.texto.dlineinfo(i)
            if info is None:
                break
            n = int(i.split(".")[0])
            cor = COR["vermelho"] if n in self.linhas_erro else (
                COR["dourado"] if n == atual else COR["apagado"])
            if n in self.linhas_erro:
                c.create_text(8, info[1] + info[3] // 2, text="✝", fill=COR["vermelho"],
                              font=("Segoe UI", 9))
            c.create_text(42, info[1], anchor="ne", text=str(n), fill=cor, font=FONTE_CODIGO)
            proximo = self.texto.index(f"{i}+1line")
            if proximo == i:
                break
            i = proximo


class IDE:
    def __init__(self, raiz, arquivo=None):
        self.raiz = raiz
        self.arquivo = None
        self.modificado = False
        self._agendado = None
        raiz.title("Evangelho IDE")
        self._icone()
        raiz.geometry("1220x800")
        raiz.minsize(800, 520)
        raiz.configure(bg=COR["fundo"])

        self._estilos()
        self._menu()
        self._barra()
        self._corpo()
        self._status()
        self._atalhos()

        if arquivo and os.path.exists(arquivo):
            self._carregar(arquivo)
        else:
            self.editor.insert("1.0", MODELO)
            self.editor.edit_reset()
            self.editor.edit_modified(False)
        self._ao_mudar()
        self.modificado = False
        self._titulo()
        self.editor.focus_set()

    # ============================================================ montagem
    def _icone(self):
        pasta = os.path.join(RAIZ, "ide", "assets")
        try:
            if os.name == "nt":
                # o .ico tem versões de 16 a 256 px: o Windows escolhe a certa
                # para a barra de título e para a barra de tarefas
                ico = os.path.join(pasta, "icone.ico")
                self.raiz.iconbitmap(ico)
                self.raiz.iconbitmap(default=ico)  # janelas filhas (Referência etc.)
            else:
                self._img_icone = tk.PhotoImage(file=os.path.join(pasta, "icone.png"))
                self.raiz.iconphoto(True, self._img_icone)
        except (tk.TclError, OSError):
            pass  # sem ícone a IDE funciona do mesmo jeito

    def _estilos(self):
        s = ttk.Style(self.raiz)
        s.theme_use("clam")
        s.configure(".", background=COR["painel"], foreground=COR["texto"], font=FONTE_UI,
                    bordercolor=COR["borda"], fieldbackground=COR["painel"])
        s.configure("TNotebook", background=COR["painel"], borderwidth=0, tabmargins=(6, 4, 0, 0))
        s.configure("TNotebook.Tab", background=COR["painel"], foreground=COR["apagado"],
                    padding=(14, 6), borderwidth=0)
        s.map("TNotebook.Tab", background=[("selected", COR["fundo"])],
              foreground=[("selected", COR["dourado"])])
        s.configure("Treeview", background=COR["fundo"], fieldbackground=COR["fundo"],
                    foreground=COR["texto"], rowheight=24, borderwidth=0, font=("Consolas", 11))
        s.configure("Treeview.Heading", background=COR["painel2"], foreground=COR["dourado"],
                    relief="flat", font=("Segoe UI Semibold", 10))
        s.map("Treeview", background=[("selected", COR["selecao"])])
        s.map("Treeview.Heading", background=[("active", COR["borda"])])
        s.configure("Vertical.TScrollbar", background=COR["painel2"], troughcolor=COR["fundo"],
                    arrowcolor=COR["apagado"], borderwidth=0)
        s.configure("Horizontal.TScrollbar", background=COR["painel2"], troughcolor=COR["fundo"],
                    arrowcolor=COR["apagado"], borderwidth=0)
        s.configure("TPanedwindow", background=COR["borda"])

    def _menu(self):
        opts = dict(tearoff=0, bg=COR["painel"], fg=COR["texto"], activebackground=COR["selecao"],
                    activeforeground=COR["dourado"], bd=0)
        barra = tk.Menu(self.raiz, **opts)

        arq = tk.Menu(barra, **opts)
        arq.add_command(label="Novo", accelerator="Ctrl+N", command=self.novo)
        arq.add_command(label="Abrir...", accelerator="Ctrl+O", command=self.abrir)
        arq.add_command(label="Salvar", accelerator="Ctrl+S", command=self.salvar)
        arq.add_command(label="Salvar como...", accelerator="Ctrl+Shift+S", command=self.salvar_como)
        exemplos = tk.Menu(arq, **opts)
        if os.path.isdir(PASTA_EXEMPLOS):
            for nome in sorted(os.listdir(PASTA_EXEMPLOS)):
                if nome.endswith(".ev"):
                    exemplos.add_command(label=nome, command=lambda n=nome: self._abrir_exemplo(n))
        arq.add_cascade(label="Exemplos", menu=exemplos)
        arq.add_separator()
        arq.add_command(label="Sair", command=self.sair)
        barra.add_cascade(label="Arquivo", menu=arq)

        exe = tk.Menu(barra, **opts)
        exe.add_command(label="▶ Executar", accelerator="F5", command=self.executar)
        exe.add_command(label="✔ Apenas analisar", accelerator="F6", command=self.analisar)
        exe.add_command(label="Limpar saída", accelerator="Ctrl+L", command=self.limpar_saida)
        barra.add_cascade(label="Executar", menu=exe)

        aj = tk.Menu(barra, **opts)
        aj.add_command(label="Referência da linguagem", accelerator="F1", command=self.referencia)
        aj.add_command(label="Sobre", command=self.sobre)
        barra.add_cascade(label="Ajuda", menu=aj)
        self.raiz.configure(menu=barra)

    def _botao(self, pai, texto, comando, cor):
        b = tk.Label(pai, text=texto, bg=COR["painel2"], fg=cor, font=("Segoe UI Semibold", 10),
                     padx=14, pady=6, cursor="hand2")
        b.bind("<Button-1>", lambda e: comando())
        b.bind("<Enter>", lambda e: b.configure(bg=COR["selecao"]))
        b.bind("<Leave>", lambda e: b.configure(bg=COR["painel2"]))
        return b

    def _barra(self):
        barra = tk.Frame(self.raiz, bg=COR["painel"], pady=6, padx=8)
        barra.pack(fill="x")
        tk.Label(barra, text="✝", bg=COR["painel"], fg=COR["dourado"],
                 font=("Segoe UI", 18)).pack(side="left", padx=(4, 2))
        tk.Label(barra, text="Evangelho", bg=COR["painel"], fg=COR["texto"],
                 font=("Segoe UI Semibold", 13)).pack(side="left", padx=(0, 16))
        self._botao(barra, "▶  Executar  F5", self.executar, COR["verde"]).pack(side="left", padx=3)
        self._botao(barra, "✔  Analisar  F6", self.analisar, COR["ciano"]).pack(side="left", padx=3)
        self._botao(barra, "⌫  Limpar", self.limpar_saida, COR["apagado"]).pack(side="left", padx=3)
        self.lbl_arquivo = tk.Label(barra, text="", bg=COR["painel"], fg=COR["apagado"], font=FONTE_UI)
        self.lbl_arquivo.pack(side="left", padx=16)
        self.lbl_versiculo = tk.Label(barra, text="", bg=COR["painel"], fg=COR["dourado"],
                                      font=("Georgia", 10, "italic"), cursor="hand2")
        self.lbl_versiculo.pack(side="right", padx=8)
        self.lbl_versiculo.bind("<Button-1>", lambda e: self._novo_versiculo())
        self._novo_versiculo()

    def _corpo(self):
        painel = ttk.PanedWindow(self.raiz, orient="vertical")
        painel.pack(fill="both", expand=True)

        self.caixa_editor = EditorComLinhas(painel)
        self.editor = self.caixa_editor.texto
        painel.add(self.caixa_editor, weight=3)

        ed = self.editor
        ed.tag_configure("estrutura", foreground=COR["dourado"], font=FONTE_CODIGO + ("bold",))
        ed.tag_configure("controle", foreground=COR["roxo"], font=FONTE_CODIGO + ("bold",))
        ed.tag_configure("io", foreground=COR["ciano"], font=FONTE_CODIGO + ("bold",))
        ed.tag_configure("constante", foreground=COR["laranja"])
        ed.tag_configure("texto", foreground=COR["verde"])
        ed.tag_configure("logico", foreground=COR["rosa"], font=FONTE_CODIGO + ("bold",))
        ed.tag_configure("funcao", foreground=COR["azul"])
        ed.tag_configure("nativa", foreground=COR["ciano"])
        ed.tag_configure("comentario", foreground=COR["apagado"], font=FONTE_CODIGO + ("italic",))
        ed.tag_configure("linha_erro", background="#3a1d27")
        ed.tag_configure("erro", underline=True, foreground=COR["vermelho"])
        ed.tag_configure("linha_atual", background=COR["linha_atual"])
        ed.tag_raise("sel")

        abas = ttk.Notebook(painel)
        painel.add(abas, weight=2)
        self.abas = abas

        # Saída
        f = tk.Frame(abas, bg=COR["fundo"])
        self.saida = tk.Text(f, font=("Consolas", 11), bg=COR["fundo"], fg=COR["texto"], bd=0,
                             padx=10, pady=6, wrap="word", state="disabled", highlightthickness=0)
        sb = ttk.Scrollbar(f, command=self.saida.yview)
        self.saida.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.saida.pack(fill="both", expand=True)
        for nome, cor in (("info", COR["apagado"]), ("ok", COR["verde"]), ("erro", COR["vermelho"]),
                          ("versiculo", COR["dourado"]), ("entrada", COR["ciano"])):
            self.saida.tag_configure(nome, foreground=cor)
        self._estilos_evangelho()
        abas.add(f, text="  Saída  ")

        self.tab_tokens = self._tabela(abas, "  Tokens  ", [
            ("#", 50), ("tipo", 160), ("lexema", 260), ("linha", 70), ("coluna", 70)])
        self.tab_ast = self._tabela(abas, "  AST  ", [("posição", 120)], arvore=True)
        self.tab_erros = self._tabela(abas, "  Erros  ", [
            ("fase", 110), ("linha", 60), ("coluna", 60), ("mensagem", 700)])
        self.tab_erros.bind("<Double-1>", self._ir_para_erro)
        self.tab_erros.bind("<Return>", self._ir_para_erro)
        self.tab_erros.tag_configure("erro", foreground=COR["vermelho"])
        self.tab_simbolos = self._tabela(abas, "  Símbolos  ", [
            ("nome", 180), ("categoria", 120), ("escopo", 240), ("linha", 70)])

    def _tabela(self, abas, titulo, colunas, arvore=False):
        f = tk.Frame(abas, bg=COR["fundo"])
        nomes = [c for c, _ in colunas]
        tv = ttk.Treeview(f, columns=nomes, show="tree headings" if arvore else "headings")
        if arvore:
            tv.heading("#0", text="nó")
            tv.column("#0", width=600)
        for nome, larg in colunas:
            tv.heading(nome, text=nome)
            tv.column(nome, width=larg, anchor="w", stretch=nome in ("mensagem", "lexema", "escopo"))
        sb = ttk.Scrollbar(f, command=tv.yview)
        tv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        tv.pack(fill="both", expand=True)
        abas.add(f, text=titulo)
        tv.aba = f
        return tv

    def _status(self):
        barra = tk.Frame(self.raiz, bg=COR["painel"], pady=3, padx=10)
        barra.pack(fill="x", side="bottom")
        self.lbl_status = tk.Label(barra, text="Pronto.", bg=COR["painel"], fg=COR["apagado"], font=FONTE_UI)
        self.lbl_status.pack(side="left")
        self.lbl_pos = tk.Label(barra, text="", bg=COR["painel"], fg=COR["apagado"], font=FONTE_UI)
        self.lbl_pos.pack(side="right")

    def _atalhos(self):
        r, ed = self.raiz, self.editor
        r.bind("<F5>", lambda e: self.executar())
        r.bind("<F6>", lambda e: self.analisar())
        r.bind("<F1>", lambda e: self.referencia())
        r.bind("<Control-n>", lambda e: self.novo())
        r.bind("<Control-o>", lambda e: self.abrir())
        r.bind("<Control-s>", lambda e: self.salvar())
        r.bind("<Control-S>", lambda e: self.salvar_como())
        r.bind("<Control-l>", lambda e: self.limpar_saida())
        ed.bind("<<Modified>>", self._modificado)
        ed.bind("<KeyRelease>", lambda e: self._atualizar_cursor())
        ed.bind("<ButtonRelease-1>", lambda e: self._atualizar_cursor())
        ed.bind("<Return>", self._enter)
        ed.bind("<Tab>", self._tab)
        ed.bind("<Shift-Tab>", self._destab)
        ed.bind("<ISO_Left_Tab>", self._destab)
        ed.bind("<KeyPress-braceright>", self._fecha_chave)
        ed.bind("<Control-slash>", self._comentar)
        ed.bind("<MouseWheel>", lambda e: self.raiz.after_idle(self.caixa_editor.desenhar_numeros))
        r.protocol("WM_DELETE_WINDOW", self.sair)

    # ========================================================== edição
    def _enter(self, evento):
        ed = self.editor
        linha = ed.get("insert linestart", "insert")
        recuo = linha[: len(linha) - len(linha.lstrip(" "))]
        if linha.rstrip().endswith("{"):
            recuo += "    "
            depois = ed.get("insert", "insert lineend").strip()
            if depois.startswith("}"):
                ed.insert("insert", "\n" + recuo + "\n" + recuo[:-4])
                ed.mark_set("insert", "insert -1line lineend")
                return "break"
        ed.insert("insert", "\n" + recuo)
        ed.see("insert")
        return "break"

    def _tab(self, evento):
        ed = self.editor
        if ed.tag_ranges("sel"):
            ini = int(ed.index("sel.first").split(".")[0])
            fim = int(ed.index("sel.last").split(".")[0])
            for n in range(ini, fim + 1):
                ed.insert(f"{n}.0", "    ")
        else:
            ed.insert("insert", "    ")
        return "break"

    def _destab(self, evento):
        ed = self.editor
        if ed.tag_ranges("sel"):
            ini = int(ed.index("sel.first").split(".")[0])
            fim = int(ed.index("sel.last").split(".")[0])
        else:
            ini = fim = int(ed.index("insert").split(".")[0])
        for n in range(ini, fim + 1):
            inicio = ed.get(f"{n}.0", f"{n}.4")
            tirar = len(inicio) - len(inicio.lstrip(" "))
            if tirar:
                ed.delete(f"{n}.0", f"{n}.{tirar}")
        return "break"

    def _fecha_chave(self, evento):
        ed = self.editor
        antes = ed.get("insert linestart", "insert")
        if antes.strip() == "" and len(antes) >= 4:
            ed.delete("insert-4c", "insert")
        return None

    def _comentar(self, evento):
        ed = self.editor
        if ed.tag_ranges("sel"):
            ini = int(ed.index("sel.first").split(".")[0])
            fim = int(ed.index("sel.last").split(".")[0])
        else:
            ini = fim = int(ed.index("insert").split(".")[0])
        linhas = [ed.get(f"{n}.0", f"{n}.end") for n in range(ini, fim + 1)]
        descomentar = all(l.lstrip().startswith("//") or not l.strip() for l in linhas)
        for n, l in zip(range(ini, fim + 1), linhas):
            if descomentar:
                pos = l.find("//")
                if pos >= 0:
                    tam = 3 if l[pos:pos + 3] == "// " else 2
                    ed.delete(f"{n}.{pos}", f"{n}.{pos + tam}")
            elif l.strip():
                ed.insert(f"{n}.0", "// ")
        self._ao_mudar()
        return "break"

    def _modificado(self, evento=None):
        if self.editor.edit_modified():
            self.modificado = True
            self._titulo()
            self.editor.edit_modified(False)
            if self._agendado:
                self.raiz.after_cancel(self._agendado)
            self._agendado = self.raiz.after(120, self._ao_mudar)

    def _ao_mudar(self):
        self._agendado = None
        realcar(self.editor)
        self.editor.tag_remove("erro", "1.0", "end")
        self.editor.tag_remove("linha_erro", "1.0", "end")
        self.caixa_editor.linhas_erro = set()
        self._atualizar_cursor()

    def _atualizar_cursor(self):
        linha, col = self.editor.index("insert").split(".")
        self.lbl_pos.configure(text=f"Ln {linha}, Col {int(col) + 1}   |   UTF-8   |   Evangelho {ev.__version__}")
        self.editor.tag_remove("linha_atual", "1.0", "end")
        self.editor.tag_add("linha_atual", "insert linestart", "insert lineend+1c")
        self.editor.tag_lower("linha_atual")
        self.caixa_editor.desenhar_numeros()

    def _titulo(self):
        nome = os.path.basename(self.arquivo) if self.arquivo else "sem_titulo.ev"
        marca = "● " if self.modificado else ""
        self.raiz.title(f"{marca}{nome} — Evangelho IDE")
        self.lbl_arquivo.configure(text=f"{marca}{nome}")

    def _novo_versiculo(self):
        v = random.choice(VERSICULOS)
        self.lbl_versiculo.configure(text=v if len(v) <= 60 else v[:57].rstrip() + "...")

    # ========================================================= arquivos
    def _pode_descartar(self):
        if not self.modificado:
            return True
        r = messagebox.askyesnocancel("Evangelho", "Salvar as alterações antes de continuar?")
        if r is None:
            return False
        return self.salvar() if r else True

    def novo(self):
        if self._pode_descartar():
            self.editor.delete("1.0", "end")
            self.editor.insert("1.0", "genesis\n    \napocalipse\n")
            self.editor.mark_set("insert", "2.4")
            self.editor.edit_modified(False)
            self.arquivo = None
            self.modificado = False
            self._ao_mudar()
            self._titulo()

    def abrir(self):
        if not self._pode_descartar():
            return
        caminho = filedialog.askopenfilename(
            initialdir=PASTA_EXEMPLOS, filetypes=[("Programas Evangelho", "*.ev"), ("Todos", "*.*")])
        if caminho:
            self._carregar(caminho)

    def _abrir_exemplo(self, nome):
        if self._pode_descartar():
            self._carregar(os.path.join(PASTA_EXEMPLOS, nome))

    def _carregar(self, caminho):
        try:
            with open(caminho, encoding="utf-8") as f:
                conteudo = f.read()
        except OSError as e:
            messagebox.showerror("Evangelho", f"Não foi possível abrir o arquivo:\n{e}")
            return
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", conteudo)
        self.editor.edit_reset()
        self.editor.edit_modified(False)
        self.editor.mark_set("insert", "1.0")
        self.arquivo = caminho
        self._ao_mudar()
        self.modificado = False
        self._titulo()
        self._status_msg(f"Aberto: {caminho}")

    def salvar(self):
        if not self.arquivo:
            return self.salvar_como()
        try:
            with open(self.arquivo, "w", encoding="utf-8") as f:
                f.write(self.editor.get("1.0", "end-1c"))
        except OSError as e:
            messagebox.showerror("Evangelho", f"Não foi possível salvar:\n{e}")
            return False
        self.modificado = False
        self._titulo()
        self._status_msg(f"Salvo: {self.arquivo}")
        return True

    def salvar_como(self):
        caminho = filedialog.asksaveasfilename(
            defaultextension=".ev", filetypes=[("Programas Evangelho", "*.ev")])
        if not caminho:
            return False
        self.arquivo = caminho
        return self.salvar()

    def sair(self):
        if self._pode_descartar():
            self.raiz.destroy()

    # ===================================================== compilação
    def _status_msg(self, texto, cor=None):
        self.lbl_status.configure(text=texto, fg=cor or COR["apagado"])

    def limpar_saida(self):
        self.saida.configure(state="normal")
        self.saida.delete("1.0", "end")
        self.saida.configure(state="disabled")

    def _estilos_evangelho(self):
        """Tags do 'cartão' em que o Evangelho do dia é exibido na aba Saída."""
        cartao = "#231d33"
        base = dict(background=cartao, lmargin1=28, lmargin2=28, rmargin=28,
                    lmargincolor=cartao, rmargincolor=cartao)
        t = self.saida.tag_configure
        t("ev_borda", background=COR["dourado"], font=("Segoe UI", 2))
        t("ev_topo", foreground=COR["dourado"], font=("Georgia", 16, "bold"), spacing1=14, **base)
        t("ev_sub", foreground=COR["apagado"], font=("Georgia", 11, "italic"), spacing1=2, **base)
        t("ev_ref", foreground=COR["ciano"], font=("Segoe UI Semibold", 12), spacing1=10, **base)
        t("ev_titulo", foreground=COR["texto"], font=("Georgia", 11, "italic"), **base)
        t("ev_sep", foreground=COR["borda"], font=("Consolas", 8), spacing1=4, spacing3=8, **base)
        t("ev_num", foreground=COR["dourado"], font=("Georgia", 9, "bold"), offset=5, spacing3=9, **base)
        t("ev_texto", foreground="#efe9dc", font=("Georgia", 13), spacing3=9, **base)
        t("ev_rodape", foreground=COR["dourado"], font=("Georgia", 12, "italic"),
          spacing1=6, spacing3=14, justify="center", **base)
        t("ev_aviso", foreground=COR["laranja"], font=("Segoe UI", 9), spacing3=12, **base)
        cores = {"Verde": "#5fbf6a", "Vermelho": "#e05555", "Roxo": "#9b6bd6",
                 "Rosa": "#f08cb4", "Branco": "#f2efe4"}
        for nome, cor in cores.items():
            t(f"ev_cor_{nome}", foreground=cor, font=("Segoe UI", 12), **base)

    def _escrever_evangelho(self, leitura):
        """Mostra o Evangelho do dia como um cartão formatado na aba Saída."""
        s = self.saida
        s.configure(state="normal")
        ins = lambda texto, *tags: s.insert("end", texto, tags)  # noqa: E731
        ins("\n", "ev_borda")
        ins("✝  Evangelho do Dia\n", "ev_topo")
        sub = leitura.get("data", "")
        if leitura.get("liturgia"):
            sub += "  ·  " + leitura["liturgia"]
        if leitura.get("cor"):
            ins(sub + "   ", "ev_sub")
            ins("●", f"ev_cor_{leitura['cor']}" if leitura["cor"] in
                ("Verde", "Vermelho", "Roxo", "Rosa", "Branco") else "ev_sub")
            ins(f" {leitura['cor']}\n", "ev_sub")
        else:
            ins(sub + "\n", "ev_sub")
        ins(leitura.get("referencia", "") + "\n", "ev_ref")
        ins(leitura.get("titulo", "") + "\n", "ev_titulo")
        ins("─" * 60 + "\n", "ev_sep")
        for num, texto in leitura.get("versiculos", []):
            if num is not None:
                ins(f"{num} ", "ev_num")
            ins(texto + "\n", "ev_texto")
        ins("Palavra da Salvação.  —  Glória a vós, Senhor!\n", "ev_rodape")
        if leitura.get("aviso"):
            ins(f"⚠ {leitura['aviso']}\n", "ev_aviso")
        ins("\n", "ev_borda")
        s.insert("end", "\n")
        s.see("end")
        s.configure(state="disabled")
        s.update_idletasks()

    def _escrever(self, texto, tag=None):
        self.saida.configure(state="normal")
        self.saida.insert("end", texto + "\n", tag)
        self.saida.see("end")
        self.saida.configure(state="disabled")
        self.saida.update_idletasks()

    def _entrada(self, nome):
        valor = simpledialog.askstring(
            "ouvir", f"Quem tem ouvidos, ouça.\n\nValor para '{nome}':", parent=self.raiz)
        valor = "" if valor is None else valor
        self._escrever(f"» {nome} = {valor}", "entrada")
        return valor

    def _preencher(self, comp):
        for tv in (self.tab_tokens, self.tab_ast, self.tab_erros, self.tab_simbolos):
            tv.delete(*tv.get_children())

        for i, t in enumerate(comp.tokens, 1):
            self.tab_tokens.insert("", "end", values=(i, t.tipo.name, t.lexema or "<EOF>", t.linha, t.coluna))

        if comp.arvore is not None:
            def inserir(pai, no, campo=None):
                texto = f"{campo}: {rotulo(no)}" if campo else rotulo(no)
                item = self.tab_ast.insert(pai, "end", text=texto, values=(f"{no.linha}:{no.coluna}",), open=True)
                for nome, filho in filhos(no):
                    inserir(item, filho, nome)
            inserir("", comp.arvore)

        for e in comp.erros:
            self.tab_erros.insert("", "end", values=(e.fase.replace("Erro ", "").replace("de ", ""), e.linha, e.coluna,
                                                       self._msg_erro(e)), tags=("erro",))

        for s in comp.simbolos:
            self.tab_simbolos.insert("", "end", values=(s.nome, s.categoria, s.escopo, s.linha))

        self.abas.tab(self.tab_erros.aba, text=f"  Erros ({len(comp.erros)})  " if comp.erros else "  Erros  ")

    @staticmethod
    def _msg_erro(e):
        return e.mensagem + (f"  →  Quis dizer '{e.sugestao}'?" if e.sugestao else "")

    def _marcar_erros(self, erros):
        ed = self.editor
        ed.tag_remove("erro", "1.0", "end")
        ed.tag_remove("linha_erro", "1.0", "end")
        linhas = set()
        for e in erros:
            if e.linha < 1:
                continue
            linhas.add(e.linha)
            ed.tag_add("linha_erro", f"{e.linha}.0", f"{e.linha}.end+1c")
            ini = f"{e.linha}.{max(e.coluna - 1, 0)}"
            fim = ed.index(f"{ini} wordend")
            if fim == ini or ed.compare(fim, ">", f"{e.linha}.end"):
                fim = f"{ini}+1c"
            ed.tag_add("erro", ini, fim)
        self.caixa_editor.linhas_erro = linhas
        self.caixa_editor.desenhar_numeros()

    def _ir_para_erro(self, evento=None):
        sel = self.tab_erros.selection()
        if not sel:
            return
        _, linha, coluna, _ = self.tab_erros.item(sel[0], "values")
        pos = f"{linha}.{max(int(coluna) - 1, 0)}"
        self.editor.mark_set("insert", pos)
        self.editor.see(pos)
        self.editor.focus_set()
        self._atualizar_cursor()

    def _compilar(self):
        fonte = self.editor.get("1.0", "end-1c")
        comp = ev.compilar(fonte)
        self._preencher(comp)
        self._marcar_erros(comp.erros)
        return comp

    def _relatar_erros(self, comp):
        fonte = comp.fonte
        self._escrever(f"✖ {len(comp.erros)} erro(s) encontrado(s):\n", "erro")
        for e in comp.erros:
            self._escrever(ev.formatar_erro(e, fonte), "erro")
            self._escrever("")
        self._status_msg(f"✖ {len(comp.erros)} erro(s) — veja a aba Erros (duplo clique leva à linha)",
                         COR["vermelho"])
        self.abas.select(self.tab_erros.aba)

    def analisar(self):
        comp = self._compilar()
        self.limpar_saida()
        if comp.ok:
            n_tokens = len(comp.tokens) - 1
            self._escrever(f"✔ Análise léxica, sintática e semântica concluídas: {n_tokens} tokens, "
                           f"{len(comp.simbolos)} símbolos.", "ok")
            self._status_msg("✔ Nenhum erro encontrado. \"Bem está, servo bom e fiel.\"", COR["verde"])
            self.abas.select(self.tab_tokens.aba)
        else:
            self._relatar_erros(comp)
        return comp

    def executar(self):
        comp = self._compilar()
        self.limpar_saida()
        self.abas.select(0)
        if not comp.ok:
            self._relatar_erros(comp)
            return
        nome = os.path.basename(self.arquivo) if self.arquivo else "sem_titulo.ev"
        self._escrever(f"── genesis: {nome} ──", "info")
        inicio = time.perf_counter()
        self._status_msg("Executando...", COR["dourado"])
        self.raiz.configure(cursor="watch")
        self.raiz.update_idletasks()
        interp = Interpretador(saida=self._escrever, entrada=self._entrada,
                               saida_evangelho=self._escrever_evangelho)
        try:
            interp.executar(comp.arvore)
        except ErroExecucao as e:
            self.raiz.configure(cursor="")
            self._escrever("")
            self._escrever(ev.formatar_erro(e, comp.fonte), "erro")
            self._marcar_erros([e])
            self.tab_erros.insert("", "end", values=("Execução", e.linha, e.coluna, e.mensagem), tags=("erro",))
            self.abas.tab(self.tab_erros.aba, text="  Erros (1)  ")
            self._status_msg(f"✖ {e.fase} na linha {e.linha}: {e.mensagem}", COR["vermelho"])
            return
        self.raiz.configure(cursor="")
        ms = (time.perf_counter() - inicio) * 1000
        self._escrever(f"── apocalipse: concluído em {ms:.1f} ms, {interp.passos} passos — Amém ──", "info")
        self._status_msg(f"✔ Executado com sucesso em {ms:.1f} ms", COR["verde"])

    # ============================================================ ajuda
    def referencia(self):
        jan = tk.Toplevel(self.raiz)
        jan.title("Referência da linguagem Evangelho")
        jan.geometry("760x620")
        jan.configure(bg=COR["fundo"])
        t = tk.Text(jan, font=("Consolas", 11), bg=COR["fundo"], fg=COR["texto"], bd=0, padx=18, pady=14,
                    wrap="word", highlightthickness=0)
        t.pack(fill="both", expand=True)
        t.tag_configure("h", foreground=COR["dourado"], font=("Segoe UI Semibold", 13))
        t.tag_configure("k", foreground=COR["roxo"])
        t.insert("end", "Palavras reservadas\n\n", "h")
        tabela = [
            ("genesis ... apocalipse", "início e fim do programa"),
            ("batizar x = 1;", "declara uma variável"),
            ("mandamento PI = 3.14;", "declara uma constante"),
            ("pregar expr;", "imprime um valor"),
            ("ouvir x;", "lê um valor do usuário"),
            ("discernir (c) {} ou_entao (c) {} senao {}", "se / senão se / senão"),
            ("vigiai (c) { }", "enquanto"),
            ("multiplicai i de 1 ate 10 passo 2 { }", "para (intervalo inclusivo)"),
            ("consumado;  perdoai;", "break  /  continue"),
            ("parabola f(a, b) { ressuscitar a + b; }", "função e retorno"),
            ("tentacao { } livrai_nos (mal) { }", "try / catch de erros de execução"),
            ("luz  trevas  nada", "verdadeiro, falso, nulo"),
            ("e  ou  nao", "operadores lógicos"),
            ("// ...   /* ... */", "comentários"),
        ]
        for k, d in tabela:
            t.insert("end", f"  {k:<44}", "k")
            t.insert("end", f"{d}\n")
        t.insert("end", "\nFunções nativas\n\n", "h")
        for nome, (_, _, _, desc) in NATIVAS.items():
            t.insert("end", f"  {desc}\n")
        t.insert("end", "\nAtalhos\n\n", "h")
        t.insert("end", "  F5 executar · F6 analisar · Ctrl+/ comentar · Tab/Shift+Tab recuar\n"
                        "  Ctrl+S salvar · Ctrl+O abrir · Ctrl+L limpar saída · duplo clique no erro = ir à linha\n")
        t.configure(state="disabled")

    def sobre(self):
        messagebox.showinfo(
            "Sobre",
            f"Evangelho {ev.__version__}\n\nUma linguagem de programação temática inspirada na vida "
            "e nos ensinamentos de Jesus Cristo.\n\nLexer → Parser → Análise Semântica → Interpretador\n\n"
            "\"No princípio era o Verbo.\" (João 1:1)")


def abrir_ide(arquivo=None):
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)  # texto nítido em telas com escala no Windows
        # faz a barra de tarefas mostrar o ícone da IDE, e não o do Python
        windll.shell32.SetCurrentProcessExplicitAppUserModelID("Evangelho.IDE.1")
    except Exception:
        pass
    raiz = tk.Tk()
    IDE(raiz, arquivo)
    raiz.mainloop()


