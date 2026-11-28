# Gramática da linguagem Evangelho

Notação **EBNF**: `{ x }` = zero ou mais repetições, `[ x ]` = opcional, `|` = alternativa,
`"x"` = símbolo terminal (token). Os não-terminais estão em minúsculas.

## 1. Especificação léxica (tokens)

| Token | Expressão regular / lexema | Observação |
|---|---|---|
| `NUMERO` | `[0-9]+ ( "." [0-9]+ )?` | inteiro ou real (`12`, `3.14`) |
| `TEXTO` | `" ( [^"\\\n] \| \\[nt"\\] )* "` | escapes: `\n` `\t` `\"` `\\` |
| `IDENT` | `[letra_] [letra dígito _]*` | aceita letras acentuadas (`pão`) |
| palavras reservadas | ver tabela abaixo | têm prioridade sobre `IDENT` |
| operadores | `+ - * / % = == != < <= > >=` | maior casamento (`<=` antes de `<`) |
| delimitadores | `( ) { } [ ] , ;` | |
| comentários | `// ...` até o fim da linha, `/* ... */` | descartados pelo léxico |
| espaços | `[ \t\r\n]+` | descartados |

### Palavras reservadas

| Lexema | Token | Significado |
|---|---|---|
| `genesis` / `apocalipse` | GENESIS / APOCALIPSE | início / fim do programa |
| `batizar` | BATIZAR | declara variável |
| `mandamento` | MANDAMENTO | declara constante |
| `parabola` | PARABOLA | declara função |
| `ressuscitar` | RESSUSCITAR | retorno de função |
| `pregar` | PREGAR | escrever na saída |
| `ouvir` | OUVIR | ler da entrada |
| `discernir` / `ou_entao` / `senao` | DISCERNIR / OU_ENTAO / SENAO | se / senão se / senão |
| `vigiai` | VIGIAI | enquanto |
| `multiplicai` `de` `ate` `passo` | MULTIPLICAI DE ATE PASSO | para (intervalo inclusivo) |
| `consumado` / `perdoai` | CONSUMADO / PERDOAI | break / continue |
| `tentacao` / `livrai_nos` | TENTACAO / LIVRAI_NOS | try / catch |
| `luz` / `trevas` / `nada` | LUZ / TREVAS / NADA | verdadeiro / falso / nulo |
| `e` / `ou` / `nao` | E / OU / NAO | operadores lógicos |

Grafias acentuadas também são aceitas como sinônimos: `gênesis`, `parábola`, `senão`,
`ou_então`, `até`, `tentação`, `não`.

## 2. Especificação sintática

```ebnf
programa       = "genesis" { declaracao } "apocalipse" ;

declaracao     = var_decl | const_decl | func_decl | comando ;
var_decl       = "batizar" IDENT "=" expressao ";" ;
const_decl     = "mandamento" IDENT "=" expressao ";" ;
func_decl      = "parabola" IDENT "(" [ parametros ] ")" bloco ;
parametros     = IDENT { "," IDENT } ;

comando        = pregar | ouvir | se | enquanto | para | retorno
               | interrompe | continua | tentacao | bloco | atrib_ou_expr ;
pregar         = "pregar" expressao ";" ;
ouvir          = "ouvir" IDENT ";" ;
se             = "discernir" "(" expressao ")" bloco
                 { "ou_entao" "(" expressao ")" bloco }
                 [ "senao" bloco ] ;
enquanto       = "vigiai" "(" expressao ")" bloco ;
para           = "multiplicai" IDENT "de" expressao "ate" expressao
                 [ "passo" expressao ] bloco ;
retorno        = "ressuscitar" [ expressao ] ";" ;
interrompe     = "consumado" ";" ;
continua       = "perdoai" ";" ;
tentacao       = "tentacao" bloco "livrai_nos" "(" IDENT ")" bloco ;
bloco          = "{" { declaracao } "}" ;
atrib_ou_expr  = alvo "=" expressao ";"
               | expressao ";" ;
alvo           = IDENT { "[" expressao "]" } ;

expressao      = ou ;
ou             = e { "ou" e } ;
e              = negacao { "e" negacao } ;
negacao        = "nao" negacao | igualdade ;
igualdade      = relacional { ( "==" | "!=" ) relacional } ;
relacional     = aditiva { ( "<" | "<=" | ">" | ">=" ) aditiva } ;
aditiva        = multiplicativa { ( "+" | "-" ) multiplicativa } ;
multiplicativa = unario { ( "*" | "/" | "%" ) unario } ;
unario         = "-" unario | posfixo ;
posfixo        = primario { "(" [ argumentos ] ")" | "[" expressao "]" } ;
primario       = NUMERO | TEXTO | "luz" | "trevas" | "nada" | IDENT
               | "(" expressao ")"
               | "[" [ argumentos ] "]" ;
argumentos     = expressao { "," expressao } ;
```

### Precedência e associatividade (da menor para a maior)

| Nível | Operadores | Associatividade |
|---|---|---|
| 1 | `ou` | esquerda |
| 2 | `e` | esquerda |
| 3 | `nao` | direita (unário) |
| 4 | `==` `!=` | esquerda |
| 5 | `<` `<=` `>` `>=` | esquerda |
| 6 | `+` `-` | esquerda |
| 7 | `*` `/` `%` | esquerda |
| 8 | `-` (unário) | direita |
| 9 | chamada `f(...)`, índice `x[i]` | esquerda |

A gramática é **LL(1)** em quase todos os pontos: cada comando começa com uma palavra
reservada diferente. A única decisão que precisa olhar adiante é `atrib_ou_expr`: o
analisador lê uma expressão e, se o próximo token for `=`, verifica se ela é um `alvo`
válido (variável ou posição de lista) e a transforma em atribuição.

## 3. Regras semânticas (verificadas antes da execução)

1. Todo nome precisa ser declarado (`batizar`, `mandamento`, `parabola`, parâmetro,
   variável do `multiplicai` ou do `livrai_nos`) antes de ser usado.
2. Um nome não pode ser declarado duas vezes no **mesmo** escopo (escopos internos podem
   esconder nomes externos).
3. `mandamento` não pode receber nova atribuição nem ser alvo de `ouvir`.
4. `ressuscitar` só dentro de `parabola`; `consumado` e `perdoai` só dentro de `vigiai`
   ou `multiplicai`.
5. Chamadas a parábolas e funções nativas devem ter o número certo de argumentos.
6. Parábolas são elevadas (*hoisting*) dentro do seu escopo — podem ser chamadas antes
   da declaração, o que permite recursão mútua.
7. Divisão por zero literal (`x / 0`) é detectada em tempo de compilação.

## 4. Semântica de execução (resumo)

* Tipos dinâmicos: número, texto, verdade (`luz`/`trevas`), lista, `nada` e parábola.
* `+` soma números, concatena listas e, se um dos lados for texto, concatena como texto.
* `/` entre inteiros com resultado exato dá inteiro (`10 / 2 = 5`); senão, real (`10 / 4 = 2.5`).
* São considerados falsos: `trevas`, `nada`, `0`, `""` e `[]`. O resto é verdadeiro.
* `multiplicai i de a ate b` inclui os dois extremos; sem `passo`, conta para trás
  sozinho quando `a > b`.
* Erros de execução (divisão por zero, índice fora da lista, tipos incompatíveis) podem
  ser capturados por `tentacao { } livrai_nos (mal) { }`; `mal` recebe a mensagem.
