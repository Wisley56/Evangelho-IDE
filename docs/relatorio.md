# Relatório Técnico — Linguagem **Evangelho**


**Disciplina:** Compiladores — AED
**Aluno(a):** _________________________
**Data:** ____/____/______

---

## 1. Descrição da linguagem proposta

*Evangelho* é uma linguagem imperativa, de tipagem dinâmica, cujo vocabulário vem da vida e
dos ensinamentos de Jesus Cristo. Cada palavra reservada foi escolhida para que o seu
significado bíblico lembre a sua função no programa:

| Palavra | Função | Por quê |
|---|---|---|
| `genesis` … `apocalipse` | início e fim do programa | o primeiro e o último livro da Bíblia |
| `batizar x = 1;` | declara variável | o batismo dá um nome |
| `mandamento PI = 3.14;` | constante | a lei não muda (Mt 5:17) |
| `pregar` / `ouvir` | saída / entrada | "Quem tem ouvidos, ouça" (Mt 11:15) |
| `discernir` / `ou_entao` / `senao` | condicional | discernir o caminho |
| `vigiai (c) { }` | enquanto | "Vigiai e orai" (Mt 26:41) |
| `multiplicai i de 1 ate 12 { }` | laço contado | a multiplicação dos pães |
| `consumado;` / `perdoai;` | break / continue | "Está consumado" (Jo 19:30) / perdoar e seguir |
| `parabola f(x) { ressuscitar x; }` | função / retorno | Jesus ensinava por parábolas; o valor "volta à vida" |
| `tentacao { } livrai_nos (mal) { }` | try / catch | o Pai-Nosso (Mt 6:13) |
| `luz` / `trevas` / `nada` | verdadeiro / falso / nulo | Jo 8:12 |

Exemplo — a Parábola dos Talentos:

```
genesis
mandamento RENDIMENTO = 2;

parabola multiplicar_talentos(talentos) {
    ressuscitar talentos * RENDIMENTO;
}

batizar recebidos = [5, 2, 1];
multiplicai i de 0 ate tamanho(recebidos) - 1 {
    pregar "Servo " + (i + 1) + " devolveu " + multiplicar_talentos(recebidos[i]);
}
apocalipse
```

A gramática completa (EBNF), a tabela de tokens e as regras semânticas estão em
`docs/gramatica.md`.

## 2. Arquitetura do interpretador

O interpretador segue o *pipeline* clássico de um compilador, com uma fase por módulo:

```
código .ev ──► Lexer ──► tokens ──► Parser ──► AST ──► Analisador ──► Interpretador ──► saída
              lexer.py             parser.py           semântico      interpreter.py
                                                       semantic.py
```

| Módulo | Responsabilidade |
|---|---|
| `tokens.py` | enumeração dos tipos de token e tabela de palavras reservadas |
| `lexer.py` | analisador léxico escrito à mão (autômato finito); gera tokens com linha/coluna |
| `parser.py` | analisador sintático descendente recursivo; um método por regra da gramática |
| `ast_nodes.py` | classes dos nós da árvore sintática abstrata |
| `semantic.py` | tabela de símbolos com escopos aninhados e verificações semânticas |
| `interpreter.py` | avaliação da AST (*tree-walking*) com ambientes encadeados |
| `builtins.py` | funções nativas (`tamanho`, `texto`, `numero`, `evangelho_do_dia`…) |
| `errors.py` | classes de erro por fase e formatação das mensagens |
| `repl.py`, `main.py` | console interativo e linha de comando |
| `ide/` | IDE gráfica em Tkinter (editor, tokens, AST, erros, símbolos) |

Cada fase só é executada se a anterior não encontrou erros. Assim o usuário vê os erros
da fase correta, sem uma cascata de falsos erros provocados pela fase anterior.

## 3. Decisões de implementação

1. **Python e só a biblioteca padrão.** O projeto roda em qualquer máquina com Python 3.10+,
   inclusive a IDE (Tkinter), sem instalar nada.
2. **Lexer escrito à mão** em vez de expressões regulares ou geradores (PLY/ANTLR): cada
   estado do autômato (número, texto, identificador, comentário) é um método, o que deixa
   claro como o reconhecimento funciona e permite mensagens de erro específicas
   (`12apostolos`, texto não fechado, `!` sozinho).
3. **Parser descendente recursivo.** A gramática foi escrita para ser praticamente LL(1):
   cada comando começa com uma palavra reservada diferente. A precedência dos operadores
   vem da própria hierarquia de regras (`ou → e → nao → igualdade → … → primario`).
4. **Recuperação de erros.** Duas técnicas:
   * *modo pânico*: ao achar um erro, o parser descarta tokens até `;`, `}` ou o início de
     um comando e continua — vários erros são mostrados de uma só vez;
   * *inserção de token*: quando falta `;` no fim da linha, `(`/`)` na condição ou `ate`
     no `multiplicai`, o erro é registrado e a análise segue como se o token existisse.
5. **Análise semântica separada** da execução: erros como variável não declarada,
   alteração de `mandamento` ou `consumado` fora de laço aparecem antes de qualquer linha
   ser executada.
6. **Sugestões ("Quis dizer...?")** usando distância de similaridade (`difflib`) entre o
   nome errado, as palavras reservadas e os nomes visíveis no escopo.
7. **Controle de fluxo com exceções internas.** `consumado`, `perdoai` e `ressuscitar`
   lançam exceções privadas do interpretador, capturadas pelo laço ou pela parábola mais
   próximos.
8. **Closures.** Cada parábola guarda o ambiente onde foi criada, permitindo funções
   aninhadas que lembram variáveis externas.
9. **Proteção contra laço infinito.** O interpretador conta passos; acima do limite
   (2 milhões) a execução é interrompida com erro — importante para a IDE não travar.
10. **Mensagens de erro temáticas**, sempre com fase, linha, coluna, trecho do código, `^`
    apontando o local e um versículo.

## 4. Exemplos de execução

**Programa válido** (`exemplos/multiplicacao_paes.ev`):

```
> python main.py exemplos/multiplicacao_paes.ev
Um menino tem 5 pães e 2 peixes.
Depois de 10 multiplicações: 5120 pães e 2048 peixes.
E recolheram 12 cestos de sobras.
Todos comeram e ficaram saciados.
```

**Erro léxico** (`exemplos/erro_lexico.ev`):

```
✝ Erro Léxico na linha 5, coluna 17: caractere inválido '#'
   5 | pregar talentos # 2;
                       ^
   "Porque Deus não é Deus de confusão, mas de paz." (1 Coríntios 14:33)
```

**Erro sintático com sugestão** (`exemplos/erro_sintatico.ev`):

```
✝ Erro Sintático na linha 3, coluna 1: 'pregr' não é um comando conhecido
   3 | pregr "Bem-aventurados os mansos";
       ^
   Quis dizer 'pregar'?
   "Preparai o caminho do Senhor, endireitai as suas veredas." (Mateus 3:3)
```

**Erro semântico** (`exemplos/erro_semantico.ev`):

```
✝ Erro Semântico na linha 5, coluna 1: 'AMAR_O_PROXIMO' é um mandamento e não pode ser alterado
```

**Tokens e AST** (`python main.py exemplos/fatorial.ev --tokens --ast`) — inserir aqui
um trecho da saída ou capturas de tela da IDE (abas *Tokens* e *AST*).

**Testes automatizados:** `python -m unittest discover tests` executa 55 testes cobrindo
as quatro fases.

## 5. Interface (IDE e REPL)

* **IDE** (`python main.py --ide`): editor com realce de sintaxe (feito com o próprio
  lexer da linguagem), numeração de linhas, sublinhado do erro na linha/coluna exatas e
  abas de *Saída*, *Tokens*, *AST*, *Erros* (duplo clique leva à linha) e *Símbolos*.
* **REPL** (`python main.py`): console interativo que mantém o estado entre comandos,
  aceita blocos em várias linhas e mostra o valor de expressões soltas.

## 6. Dificuldades e aprendizados

> Escreva aqui, com suas palavras, o que foi difícil e o que você aprendeu. Algumas
> perguntas para guiar:
>
> * Como você decidiu as palavras reservadas e a estrutura da gramática?
> * O que foi mais difícil: a precedência de operadores, a recuperação de erros, os
>   escopos da análise semântica?
> * Que erro ou bug te fez entender melhor alguma fase do compilador?
> * O que você faria diferente ou acrescentaria (tipos estáticos, gerar código Python,
>   dicionários, classes…)?

## 7. Como executar

```
python main.py                              # REPL
python main.py exemplos/fatorial.ev         # executar um programa
python main.py exemplos/fatorial.ev --tokens --ast --simbolos
python main.py --ide                        # IDE gráfica
python -m unittest discover tests           # testes
```
