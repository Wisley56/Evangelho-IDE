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

A linguagem também tem funções nativas: `tamanho`, `texto`, `numero`, `tipo`,
`acrescentar`, `remover`, `aleatorio`, `raiz`, `arredondar` e **`evangelho_do_dia`**. Esta
última busca na internet o Evangelho da liturgia católica do dia (ou de uma data
escolhida) e o devolve como texto:

```
pregar evangelho_do_dia();                // Evangelho de hoje
batizar natal = evangelho_do_dia(25, 12); // de uma data do ano atual
pregar evangelho_do_dia(25, 12, 2025);    // de uma data completa
```

A gramática completa (EBNF), a tabela de tokens e as regras semânticas estão em
`docs/gramatica.md`.

## 2. Arquitetura do interpretador

O interpretador segue o pipeline padrão de um compilador, com cada fase em um módulo separado:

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
| `liturgia.py` | acesso à API de Liturgia Diária, cache e salvaguardas sem internet |
| `errors.py` | classes de erro por fase e formatação das mensagens |
| `repl.py`, `main.py` | console interativo e linha de comando |
| `ide/` | IDE gráfica em Tkinter (editor, tokens, AST, erros, símbolos) e ícone |
| `evangelho_ide.py`, `gerar_exe.ps1` | entrada da IDE e script que gera o executável `.exe` |

`evangelho_do_dia` não precisou de mudanças no lexer, no parser nem na análise semântica:
pra essas fases é só um identificador normal na tabela de símbolos com 0 a 3 argumentos. 
Todo o acesso à rede fica na implementação, que é chamada pelo interpretador — separar as 
fases facilita muito isso.

Cada fase só roda se a anterior não teve erros. Isso faz o usuário ver os erros certos,
sem uma enxurrada de erros bobos por causa da fase anterior.

## 3. Decisões de implementação

1. **Python e só a biblioteca padrão.** O projeto roda em qualquer máquina com Python 3.10+,
   inclusive a IDE (Tkinter) e acesso à internet (`urllib`), sem dependências extras.
   Ferramentas de fora só foram usadas pra coisas não-essenciais: Pillow pra desenhar o
   ícone e PyInstaller pra gerar o `.exe`.
2. **Lexer escrito à mão** em vez de usar regex ou geradores como PLY/ANTLR: cada estado
   do autômato (número, texto, identificador, comentário) é um método, o que deixa claro
   como funciona e permite mensagens de erro bem específicas (`12apostolos`, texto não 
   fechado, `!` solto).
3. **Parser descendente recursivo.** A gramática é praticamente LL(1) porque cada comando
   começa com uma palavra reservada diferente. A precedência dos operadores sai da 
   hierarquia das regras (`ou → e → nao → igualdade → … → primario`).
4. **Recuperação de erros.** Duas estratégias:
   * *modo pânico*: quando encontra um erro, o parser pula tokens até `;`, `}` ou o início
     de outro comando e segue — assim mostra vários erros de uma vez;
   * *inserção de token*: quando falta `;`, `(`/`)` ou `ate`, registra o erro e continua
     como se o token estivesse lá.
5. **Análise semântica separada** da execução: erros como variável não declarada, tentar
   mudar `mandamento` ou usar `consumado` fora de laço aparecem antes de rodar nada.
6. **Sugestões ("Quis dizer...?")** usando distância de similaridade (`difflib`) pra
   comparar o nome errado com as palavras reservadas e nomes visíveis.
7. **Controle de fluxo com exceções internas.** `consumado`, `perdoai` e `ressuscitar`
   lançam exceções internas capturadas pelo laço ou função mais perto.
8. **Closures.** Cada parábola guarda o ambiente onde foi criada, permitindo funções
   dentro de funções que acessam variáveis de fora.
9. **Proteção contra laço infinito.** O interpretador conta passos; depois de 2 milhões
   interrompe com erro — importante pra IDE não travar.
10. **Mensagens de erro temáticas** com fase, linha, coluna, trecho, `^` apontando o erro
    e um versículo.
11. **`evangelho_do_dia` com proteção.** A função consulta a API pública
    `https://liturgia.up.railway.app/v2/` (projeto *liturgia-diaria*). Como a rede pode
    falhar, tem quatro camadas de proteção pra o programa não quebrar sem internet:
    * até 3 tentativas com esperas crescentes (1,5 s, 4 s e 6 s) — algumas redes cortam a
      primeira conexão e o servidor free demora a acordar;
    * cache em memória pra não buscar a mesma data duas vezes;
    * cache em disco (`~/.evangelho/cache_liturgia.json`) com as leituras já baixadas;
    * por último, uma passagem embutida no código (Jo 1,1-5 ou Mt 5,3-10), com aviso.

    A API manda o texto com os números dos versículos junto às palavras
    (`…cego. 2Os discípulos…`). Uma regex separa cada versículo: um número só conta como
    marcador se vem depois de espaço, colchete ou aspas, está colado a uma letra e é maior
    que o anterior. Então "38 anos" não vira marcador.

    O valor retornado é um `TextoEvangelho`, subclasse de `str`: pra a linguagem é texto
    normal (funciona com `pregar`, `+` e `tamanho`), mas carrega também a leitura estruturada
    que a IDE usa pra mostrar um cartão formatado.
12. **Distribuição como `.exe`.** O PyInstaller empacota o Python, a IDE, os exemplos e o
    ícone num único executável (`dist\EvangelhoIDE.exe`, uns 12 MB) que roda no Windows sem
    Python instalado. Como o exe extrai os arquivos pra uma pasta temporária, a IDE acha os
    exemplos e o ícone usando `sys._MEIPASS` quando está empacotada.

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

**Evangelho do dia** (`exemplos/evangelho_do_dia.ev`, com internet):

```
✝ EVANGELHO DO DIA — 28/11/2026
═══════════════════════════════
Sábado da 34ª Semana do Tempo Comum  ·  cor litúrgica: Verde
Lc 21,34-36 — Proclamação do Evangelho de Jesus Cristo segundo Lucas

 34  Naquele tempo, disse Jesus aos seus discípulos: “Tomai cuidado para que
     vossos corações não fiquem insensíveis por causa da gula, da embriaguez e
     das preocupações da vida e esse dia não caia de repente sobre vós;
 35  pois esse dia cairá como uma armadilha sobre todos os habitantes de toda
     a terra.
 36  Portanto, ficai atentos e orai a todo momento, a fim de terdes força para
     escapar de tudo o que deve acontecer e para ficardes em pé diante do
     Filho do Homem”.

Palavra da Salvação. — Glória a vós, Senhor!
```

Sem internet e sem cache, a saída termina com o aviso
`(sem conexão com a internet; exibindo uma passagem guardada no próprio interpretador)`.
Para demonstrar esse caso, basta definir a variável de ambiente `EVANGELHO_OFFLINE=1`.

**Tokens e AST** (`python main.py exemplos/fatorial.ev --tokens --ast`) — inserir aqui
um trecho da saída ou capturas de tela da IDE (abas *Tokens* e *AST*).

**Testes automatizados:** `python -m unittest discover tests` executa 62 testes cobrindo
as quatro fases e a função `evangelho_do_dia`. Nos testes da função a rede é simulada
(`unittest.mock`), então eles rodam sem internet e cobrem os casos online, cache em disco e
passagem embutida.

## 5. Interface (IDE e REPL)

* **IDE** (`python main.py --ide`): editor com destaque de sintaxe (feito com o próprio
  lexer da linguagem), número de linhas, sublinhado do erro na linha/coluna exatas e
  abas de *Saída*, *Tokens*, *AST*, *Erros* (clica duas vezes e vai pra linha) e *Símbolos*.
* **Evangelho na IDE:** quando o programa faz `pregar evangelho_do_dia();`, a aba *Saída*
  mostra um cartão com título dourado, data, nome do dia litúrgico, cor, referência e cada
  versículo com número em destaque. Sem internet, o cartão avisa se veio do cache ou do 
  texto embutido.
* **Ícone e executável:** a IDE tem um ícone próprio (um livro com uma cruz dourada na capa),
  desenhado por código em `ide/assets/gerar_icone.py`, e pode ser distribuída como 
  `EvangelhoIDE.exe`, aberto com dois cliques.
* **REPL** (`python main.py`): console interativo que mantém o estado entre comandos,
  aceita blocos em várias linhas e mostra o valor de expressões soltas.

---

## 6. Dificuldades e aprendizados

**Como decidi as palavras reservadas e a estrutura da gramática**

Comecei listando os comandos essenciais de qualquer linguagem imperativa: declarar variável,
imprimir, ler, condição, repetição, função e retorno. Pra cada um procurei uma palavra ou 
trecho do Evangelho com significado parecido. Assim a palavra lembra a função e não fica 
só decoração.

| Evangelho | Por que tem relação com o cristianismo | Parecida com |
|---|---|---|
| `genesis` / `apocalipse` | primeiro e último livro da Bíblia: início e fim | `begin`/`end` do Pascal, `inicio`/`fimalgoritmo` do Portugol |
| `batizar` | no batismo a pessoa fica nova, se torna filho(a) de Deus | `var`, `let` |
| `mandamento` | os mandamentos não mudam (Mt 5,17) | `const`, `final` |
| `pregar` | Jesus pregava pras multidões | `print`, `escreva` |
| `ouvir` | "Quem tem ouvidos, ouça" (Mt 11,15) | `input`, `leia` |
| `discernir` / `ou_entao` / `senao` | discernir o caminho certo | `if` / `else if` / `else` |
| `vigiai` | "Vigiai e orai" (Mt 26,41): ficar atento enquanto algo for verdadeiro | `while`, `enquanto` |
| `multiplicai ... de ... ate` | a multiplicação dos pães, que se repetiu até alimentar todos | `for`, `para i de 1 ate 10` do Portugol |
| `consumado` | "Está consumado" (Jo 19,30): o fim, encerra o laço | `break` |
| `perdoai` | perdoar e seguir em frente, pula pra próxima volta | `continue` |
| `parabola` | Jesus ensinava por parábolas, blocos de ensino reutilizáveis | `def`, `function` |
| `ressuscitar` | o valor "volta" pra quem chamou a função | `return` |
| `tentacao` / `livrai_nos` | "Não nos deixeis cair em tentação, mas livrai-nos do mal" (Mt 6,13) | `try` / `catch` |
| `luz` / `trevas` / `nada` | "Eu sou a luz do mundo" (Jo 8,12) | `true` / `false` / `null` |

Na estrutura da gramática, me baseei em linguagens que conheço: chaves `{ }` pra blocos,
`;` no fim dos comandos e parênteses na condição, como em C e Java. O laço 
`multiplicai i de 1 ate 12` segue o Portugol que usamos no começo do curso. 
Cada comando começa com uma palavra diferente, isso facilitou muito o parser porque olhando
só o primeiro token já sabe qual regra seguir.

**O que foi mais difícil**

O mais complicado foi pensar em todos os erros que o programador pode fazer e em como
tratar cada um. Escrever o caminho certo foi simples. O trabalho maior foi responder
perguntas tipo:

- Em qual fase cada erro aparece? Um `#` no meio do código é erro léxico. Esquecer `;` é
  erro sintático. Usar variável que não existe é erro semântico. Dividir por zero só 
  aparece na execução.
- O que fazer depois de achar o erro? Se parasse no primeiro, o usuário teria que corrigir
  e rodar de novo várias vezes. Por isso implementei recuperação em modo pânico: o parser
  pula tokens até `;`, `}` ou o início de outro comando e continua.
- Como deixar a mensagem útil? Precisa dizer a linha, coluna, o que era esperado, o que foi
  encontrado e, quando possível, sugerir a palavra certa.

Comparando, a precedência de operadores foi mais tranquila: depois que entendi que cada
nível de precedência vira uma função que chama a do nível seguinte, ela "sai sozinha" da 
gramática. Os escopos da análise semântica deram trabalho, principalmente decidir onde a
variável do `multiplicai` e o parâmetro de uma parábola deveriam existir.

**Um erro que me ensinou muito**

O caso que mais me ensinou foi um erro em cascata. Num teste esqueci o `;` no fim de uma
linha e escrevi `pregr` em vez de `pregar` na linha de baixo. O compilador apontava o erro
na linha errada, "engolia" a linha seguinte e a sugestão de `pregar` nunca aparecia. Pra 
resolver mudei duas coisas:

- o erro de `;` faltando passou a apontar pro fim da linha anterior (que é onde falta mesmo);
- o parser passou a seguir em frente como se o `;` estivesse lá (recuperação por inserção
  de token).

Algo parecido acontecia com erros léxicos: um caractere inválido tipo `#` era descartado,
o parser recebia uma sequência quebrada de tokens e gerava vários erros sintáticos falsos.
Daí entendi por que cada fase só deve rodar se a anterior não teve erros.

**O que eu faria diferente ou acrescentaria**

- Operadores de atribuição composta tipo `+=` e `-=`. Agora é preciso escrever `x = x + 1`.
- Um laço pra percorrer listas sem índice, tipo `multiplicai cada nome em discipulos { }`.
- Avisos (não erros) pra variáveis declaradas e nunca usadas.
- Dicionários pra guardar pares chave-valor.
- Um modo que traduza o programa pra Python, transformando o interpretador também em 
  tradutor.
- Um tema claro na IDE e mais exemplos baseados em outras parábolas.

---

## 7. Como executar

```
python main.py                              # REPL
python main.py exemplos/fatorial.ev         # executar um programa
python main.py exemplos/fatorial.ev --tokens --ast --simbolos
python main.py --ide                        # IDE gráfica
python -m unittest discover tests           # testes
powershell -ExecutionPolicy Bypass -File gerar_exe.ps1   # gera dist\EvangelhoIDE.exe
```

No Windows, se o comando `python` não existir, use `py`. O `EvangelhoIDE.exe` também pode
ser aberto direto, sem Python instalado.
