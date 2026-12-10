<p align="center">
  <img src="ide/assets/icone.png" alt="Ícone da IDE Evangelho: um livro com uma cruz dourada na capa" width="140">
</p>

<h1 align="center">Evangelho</h1>

> *"No princípio era o Verbo."* — João 1:1

**Evangelho** é uma linguagem de programação temática, inspirada na vida e nos
ensinamentos de Jesus Cristo. Vem com interpretador completo em Python:
**analisador léxico → sintático → semântico → interpretador**, além de **IDE gráfica**,
**REPL** e **mensagens de erro com versículos**.

## 🎬 Apresentação

<p align="center">
  <a href="video/apresentacao.mp4">
    <img src="video/capa.png" alt="Assista à apresentação da linguagem Evangelho (7min30)" width="720">
  </a>
</p>

<p align="center">
  <a href="video/apresentacao.mp4"><b>▶ Assistir à apresentação</b></a> (MP4, 7min30)
</p>

```
genesis
parabola fatorial(n) {
    discernir (n <= 1) { ressuscitar 1; }
    ressuscitar n * fatorial(n - 1);
}

multiplicai i de 1 ate 5 {
    pregar i + "! = " + fatorial(i);
}
apocalipse
```

## Como rodar

Requisito: **Python 3.10+** (só a biblioteca padrão). No Windows, use `py` no lugar de
`python`.

```powershell
py main.py --ide
```

```powershell
py main.py exemplos/parabola_talentos.ev --tokens --ast --simbolos
```

```powershell
py main.py
```

```powershell
py -m unittest discover tests
```

### Executável da IDE (Windows)

`dist\EvangelhoIDE.exe` roda sem precisar de Python instalado. Pra gerá-lo de novo
(usa o PyInstaller):

```powershell
powershell -ExecutionPolicy Bypass -File gerar_exe.ps1
```

## A linguagem em uma tabela

| Evangelho | Equivale a |
|---|---|
| `genesis` … `apocalipse` | início / fim do programa |
| `batizar x = 10;` | variável |
| `mandamento PI = 3.14;` | constante |
| `pregar expr;` / `ouvir x;` | print / input |
| `discernir (c) {…} ou_entao (c) {…} senao {…}` | if / else if / else |
| `vigiai (c) {…}` | while |
| `multiplicai i de 1 ate 10 passo 2 {…}` | for (inclusivo) |
| `consumado;` / `perdoai;` | break / continue |
| `parabola f(a, b) {…}` / `ressuscitar v;` | função / return |
| `tentacao {…} livrai_nos (mal) {…}` | try / catch |
| `luz` / `trevas` / `nada` | true / false / null |
| `e` / `ou` / `nao` | and / or / not |

Funções nativas: `tamanho`, `texto`, `numero`, `tipo`, `acrescentar`, `remover`,
`aleatorio`, `raiz`, `arredondar` e `evangelho_do_dia` (traz o Evangelho da liturgia do dia
via internet, com fallback offline).

## Estrutura

```
evangelho/      núcleo: tokens, lexer, parser, AST, semântica, interpretador, erros, REPL
ide/            IDE gráfica em Tkinter
exemplos/       programas de exemplo (.ev), incluindo exemplos com erros
tests/          testes automatizados (unittest)
docs/           gramática (EBNF) e relatório técnico
main.py         linha de comando
```

Detalhes da gramática em [docs/gramatica.md](docs/gramatica.md) e da arquitetura em
[docs/relatorio.md](docs/relatorio.md).
