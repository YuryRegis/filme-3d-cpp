# Da ficha ao personagem 3D (estilo anime, nível baixo)

Entrada: uma prancha com **cinco vistas de corpo inteiro** do mesmo personagem. Saída: um modelo 3D pintado, com giro de 360°, folha ao lado
da ficha e notas. É um módulo opcional, com ambiente Python próprio; os filmes em C++ não dependem dele.

`C` abaixo é `python3 <skill>/scripts/ficha.py`.

## O que prometer ao autor

- Só existe o nível **baixo**: uma rodada, personagem reconhecível nas cinco vistas, com defeitos pequenos que você lista. Não prometa o nível
  médio ou alto nem 95% de semelhança: nenhum foi provado.
- Tempo: de 20 a 30 min, sendo de 5 a 10 da sua leitura e o resto de cálculo (12 e 19 min nos dois testes), medido em Mac Apple Silicon.
- O resultado é o personagem parado, girando. Não há esqueleto nem poses, e ele **ainda não entra nos filmes do motor C++**.

## Requisitos da prancha

Sem prancha no pedido: `references/pranchas-e-custos.md` (como obter e portão de custo).

Cinco figuras lado a lado, da mesma altura, em pé, braços baixos e afastados do corpo, fundo liso e escuro, nesta ordem: 3/4 frente, frente, perfil,
3/4 costas, costas. Outra ordem: `recortar --ordem`. O resto da prancha é ignorado. Fundo claro, menos vistas ou figuras encostadas: peça outra prancha.
Roupa quase da cor do fundo funciona, mas confira o recorte com atenção.

**Sem molde:** barba, bigode, lenço, brincos, capuz, capa, chapéu, cabeça sem cabelo, asas, cauda e animais. Os pequenos (barba, brinco) saem só pintados.
Os que mudam a silhueta (capa, capuz) param aqui: avise antes de calcular.

## Passo a passo

1. `C doctor`. Se faltarem bibliotecas, diga que `C instalar` baixa cerca de 1 GB (numpy, scipy, Pillow, scikit-image e PyTorch, todas de licença
   permissiva) e **espere o OK**. Se o autor já tem um ambiente com elas, use `FICHA_PY=/caminho/bin/python`.
2. `C novo PASTA --prancha IMG --nome NOME` e abra `saida/recorte.png`. Magenta é fundo. Defeito: leia a posição com
   `C grade PASTA prancha x0 y0 x1 y1`, escreva polígonos em `recorte.json` e rode `C recortar PASTA`:
   `{"tira": [[[x,y],...]], "poe": [...]}`. `tira` só apaga pixel escuro, então pode encostar na mão; `poe` preenche buraco na figura.
   Sobra escura logo abaixo da barra ou entre braço e quadril conta como roupa e estica a peça: tire, principalmente com roupa preta.
   `recorte.json` usa px da **prancha**; `leitura.json`, px da **vista**, que começa em (0, 0) no canto da figura.
   Faça isso **antes** de marcar: mudar o recorte pode deslocar as coordenadas da vista.
3. Rode `C grade PASTA VISTA` nas cinco vistas, e de novo por partes: cabeça, tronco, pernas e pés. No rosto, caixa de uns 50 px. Leia os
   números nas linhas; não estime de memória.
4. Escreva `PASTA/leitura.json` (abaixo). Modelo completo, de um senhor de cardigã e óculos: `assets/ficha/exemplo_leitura.json`.
   Use-o pelo formato; os números são só dele.
5. `C conferir PASTA`, abra `saida/mapa.png` e corrija até cada peça ocupar a área certa. É o passo que mais decide o resultado e custa só segundos.
6. `C tudo PASTA` em segundo plano. É retomável; se `leitura.json` mudar, recalcula tudo.
7. Abra `saida/NOME_vistas.png` (ficha, pintura única, pintura por ângulo), `NOME_rosto.png` e quadros de `NOME_giro.mp4`. Entregue com os defeitos.

8. Quando o autor der o resultado por encerrado, ofereça `C limpar PASTA`: cada personagem deixa cerca de 1,4 GB de cache. O comando só apaga o cache;
   modelo, pintura e resultados ficam. Recalcular depois funciona, só demora um pouco mais.

É **uma rodada**: depois de `tudo`, não refaça a leitura para melhorar a nota sem o autor pedir. Erro de execução pode ser corrigido; conte o que mudou.

## leitura.json

Tudo em px **da própria vista** (x para a direita, y para baixo), como na grade.

**Lados.** `_e` é o lado que aparece à **esquerda da imagem na vista de frente**; `_d`, à direita. No perfil virado para a direita da imagem, o lado visível é `_e`.
Nas costas inverte: `_e` fica à direita da imagem.

```json
{"guinada": {}, "pecas": [], "sementes": {}, "rosto": {}, "oculos": null, "maos": null, "sem_molde": []}
```

**`guinada`**: vazio se a figura do 3/4 frente olha para a **direita** da imagem. Se olha para a esquerda, `{"34frente": -28}`. Perfil e 3/4 costas precisam
olhar para a direita.

**`pecas`**: lista `[nome, tipo]` ou `[nome, tipo, extra]`. Use estes nomes quando existirem, porque as regras os reconhecem.

| Nome | Tipo | Observação |
|---|---|---|
| `pele_cabeca`, `pescoco` | `cabeca`, `pescoco` | obrigatórios; a barba conta como `pele_cabeca` |
| `orelha_e/_d`, `braco_e/_d` | `orelha`, `braco` | obrigatórios; o braço vai da manga até a ponta da mão |
| `cabelo` | `cabelo_curto`, `cabelo_longo` ou `cabelo_preso` | veja abaixo |
| `camisa` | `tronco`, ou `casaco` se aberto na frente | |
| `camiseta` | `["camiseta","por_dentro","camisa"]` | o que aparece dentro do casaco |
| `gola`, `cinto` | `["gola","faixa","camisa"]` | faixa em volta da peça de base; gola da mesma cor da camisa, sem divisa visível: não marque |
| `manga_e/_d` | `manga` | curta ou comprida |
| `calca`, `saia` | `calca`, `saia` | bermuda também é `calca` |
| `bolso_e/_d` | `["bolso_e","bolso","calca"]` | só se for bem visível |
| `perna_e/_d`, `meia_e/_d` | `perna`, `meia` | só se a pele ou a meia aparece, mesmo que seja o tornozelo |
| `sapato_e/_d` | `tenis` ou `boneca` | bota e sapato fechado: `tenis` |
| `tranca_e/_d` e laços | `tranca`, `laco_tranca`, `laco_topo` | |

**Cabelo.** Curto: `cabelo_curto`. Solto e comprido: `cabelo_longo`. Com coque, rabo ou metade presa: `cabelo_preso`, com um terceiro item (px de cada vista,
`null` no que não se vê):

```json
["cabelo", "cabelo_preso", {
  "presos": [{"frente": [cx, null, rx, null], "perfil": [cx, cy, rx, ry], "34costas": [...], "costas": [...], "lobos": []}],
  "rabo": {"perfil": [[x, y, raio], ...]},
  "soltas": [{"frente": [[x,y],...], "perfil": [[x,y],...], "larg": 1.7}],
  "risca": 47}]
```

`presos` são os coques; `lobos`, bojos extras do mesmo coque; `rabo`, um tubo redondo centrado nas costas, de cima para baixo; `soltas`, mechas com o mesmo
número de pontos nas duas vistas (marque um lado só: o outro sai espelhado; `larg` é **meia** largura); `risca`, o x da divisão na frente. Inclua só o que existe. Metade preso com o comprimento solto: o nó em `presos` e o comprimento em
`rabo`. O tubo sai mais roliço que na ficha; registre como defeito.

**`sementes`**: `{vista: {peca: [traço, ...]}}`, cada traço uma lista de pontos ligados por reta. O computador faz a peça crescer a partir deles até a linha escura ou a mudança de cor.
- Marque cada peça em **todas as vistas em que aparece**, inclusive lascas do outro lado (sapato de trás, orelha distante).
- De 200 a 400 pontos no total. Passe pelo meio da peça e chegue perto das pontas, sem cruzar a borda nem outra peça.
- Marque cada área de cor diferente da mesma peça: sombra forte, brilho, estampa. Estampa ou logo no peito precisa de um traço da **camisa** por cima,
  senão vira buraco.
- Onde duas peças têm a mesma cor (manga e camisa, cabelo e fundo da nuca), ponha pontos dos dois lados, perto da divisa.

**`rosto`**, na grade ampliada:
- `olho`: `frente_e`, `frente_d`, `34frente_e`, `34frente_d`, `perfil` → `[x esquerda, x direita, y topo, y base]` do olho aberto, com cílios e sem a sobrancelha.
- `sobr`: as mesmas cinco chaves → 5 pontos no meio do traço, **da ponta do nariz para a de fora**.
- `boca`: `frente`, `34frente`, `perfil` → 5 pontos da esquerda para a direita.
- `nariz1`: `frente`, `34frente`, `perfil` → `[x, y]` da marca do nariz. `nariz2`: a segunda marca, se houver.
- `queixo`: nas **cinco** vistas, o y da linha do queixo (barba incluída); de costas, onde a nuca encontra a gola (cabelo por cima: use a altura do alto da gola). Separa a cabeça na nota.
- `apaga` (opcional): traços que a vista não mostra. Padrão: `{"nariz1": ["perfil"], "nariz2": ["perfil"]}`. Sem segunda marca: `"nariz2": ["frente","34frente","perfil"]`.
- `olho_forma` (opcional): `{"perfil": "34frente_e"}` quando o aro dos óculos cobre quase todo o olho de perfil.

**`oculos`** (`null` se não usa), medido no **meio** do traço da armação:
- `traco`: espessura em px. `aro`: por vista, `{"e": [cx, cy, meia largura, meia altura], "d": [...]}`; no `perfil` e no `34costas`, só `e`.
- `ponte`: de 3 a 4 pontos em `34frente` e `frente`; `"perfil": []`.
- `haste`: da lente à orelha em `34frente`, `frente` (lado `e`), `frente_d`, `perfil`, `34costas`.
- `saliente`: por vista (`34frente`, `perfil`, `34costas`), polígono da parte do aro ou da lente que passa **para fora do contorno do rosto**. Sem isso o rosto cresce até a lente.

**`maos`**: só com **manga comprida**, quando apenas a mão aparece, e com óculos; veja o exemplo. Com braço à mostra, `null`: a mão sai do molde do braço, com dedos simplificados.

**`sem_molde`**: o que a ficha tem e o módulo não modela. Vira aviso e entra na entrega.

## Ler as notas

São duas linhas, e valem **juntas**. *Pintura por ângulo* usa uma pintura para cada vista e fica alta mesmo com forma errada. *Pintura única* é a mesma pintura em
todos os ângulos e mostra o quanto o 3D se sustenta: abaixo de 65 numa vista, a forma ali está ruim. Referência: um idoso de óculos
deu média de 85,9 por ângulo (pior vista 71,2, o perfil) e 74,0 na única (pior 61,2). O rosto puxa a nota para baixo: a medida se fecha em olhos, nariz e boca. A nota não vê mão em garra, peça saltando nem rosto estranho entre as vistas: **olhe o giro**.

## Defeitos conhecidos

| Defeito | Causa |
|---|---|
| Disco ou ponta clara na cintura | camadas do tronco (blusa, cinto, casaco) se atravessam |
| Dedos picotados | o molde do braço simplifica a mão |
| Gola com tiras de pele | gola aberta ou colarinho lido como faixa |
| Bico ou furinhos no cabelo | poucas sementes perto do contorno |
| Logo ou estampa espelhada, do lado errado do peito, na metade do giro que a ficha não mostra | a pintura é copiada de um lado para o outro. **Avise sempre que houver marca** |
| Rosto perde a identidade: sobrancelha fina, olho arregalado, armação fina e clara vira grossa e escura | olho com poucos px na ficha; traço dos óculos com cor e espessura do estilo |
| Barra da manga curta rasgada, calombo no pulso | molde da manga curta e do braço |
| Traço cintila em alguns ângulos do giro | troca entre as pinturas de duas vistas |

Se uma peça saltar do corpo ou o rosto ficar irreconhecível, não entregue como nível baixo: mostre, explique a causa e pergunte se o autor quer outra rodada.
