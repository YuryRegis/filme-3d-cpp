# Estilo desenho animado

Os exemplos citam dois trabalhos: o **piloto** (30 s, falcão-robô e avião) e o **take giratório** (criança, gato, árvore, casinha, lago e chuva).

## A ideia central

O desenho não sai de um filtro aplicado sobre um 3D realista. Ele sai de **quatro decisões tomadas dentro do render**:

1. **Cor chapada:** cada material tem uma cor de luz e uma cor de sombra, com borda dura entre elas.
2. **Traço a tinta:** o motor desenha a linha onde muda o objeto, a peça ou o ângulo da superfície.
3. **Personagem e fundo tratados de forma diferente:** personagem com tinta e cor chapada; fundo pintado, sem linha e com pincelada.
4. **Movimento em poses:** o personagem muda 12 vezes por segundo; câmera e fundo, 24.

A terceira decisão é a que mais aproxima o resultado de animação tradicional.

## Como ler a imagem de estilo

Escreva estas respostas antes de programar. Elas viram parâmetros do motor.

- **Traço:** existe? De que cor? A silhueta é mais grossa que as linhas internas?
- **Tons:** quantos por cor? A borda entre luz e sombra é dura ou macia?
- **Cor da sombra:** para que matiz ela vai? Raramente é a cor base escurecida.
- **Fundo:** pintado, chapado ou detalhado? Tem linha?
- **Brilhos:** onde aparecem e com que forma?
- **Cor de destaque:** existe uma cor reservada para um só elemento?

Descreva o estilo por essas características, não pelo nome de um estúdio. Não copie personagens, cenários nem músicas de obras existentes.

## Técnicas de imagem

### Cor chapada
- Duas cores por material: base e sombra (`Surf.shade`). Escolha a sombra na paleta da cena, não multiplicando a base por cinza. No piloto, branco quente com sombra malva.
- O motor soma, sozinho, um terceiro tom na face mais oposta à luz: a sombra 14% mais escura. Brilho e luz de contorno são opcionais, também de borda dura.
- Sem textura de sujeira, rebites ou granulado no personagem. Um modelo feito para o realismo precisa ser **limpo**: foi o que fizemos com o avião.
- As normais da malha desenham a sombra. Normais suaves dão manchas limpas; normais ruidosas parecem sujeira.
- As cores do motor são lineares. Converta o hexadecimal com `hex()`.

### Traço a tinta
Para cada amostra, raios vizinhos verificam o que há ao redor:

| Linha | Quando aparece | Raio da busca (804 linhas) |
|---|---|---|
| Silhueta, grossa | Muda o objeto ou a peça **e** há salto de profundidade | 2,3 px |
| Entre peças, fina | Muda o número da peça | 1,15 px |
| Dobra, fina e mais clara | Ângulo entre superfícies acima de uns 57° | 1,15 px |

- **Cada peça precisa de um número próprio**, gravado no alfa da cor do vértice e diferente do das vizinhas. É isso que separa penas, placas e painéis. Planeje na modelagem.
- As linhas internas somem com a distância (`inkPix`). Sem isso, o personagem vira uma mancha preta em plano aberto.
- A linha clareia com a névoa e atrás de véus transparentes.

### Fundo pintado
- Materiais de fundo não recebem linha (`bg = true`) e passam por um filtro de pincel (Kuwahara, 8 setores, raio de uns 3 px).
- Nuvens com poucos tons fixos, como guache: cinco no piloto. Parte das bordas é dura e parte se desfaz.
- O ruído da pincelada fica **preso ao objeto**, com tamanho constante na tela. Preso à tela, o fundo parece escorregar; sorteado a cada quadro, ele ferve.
- O que está longe se dissolve na cor exata do céu naquela direção.

### Personagens, natureza e cenário
Código de exemplo em `<skill>/assets/exemplos/`.

**Modelar por campos de distância (SDF).** Cada peça é uma função que combina esferas, elipsoides e cones com união suave, depois convertida em malha. Dá formas orgânicas limpas, com sombra sem ruído, e cada peça já sai com cor e número próprios para o traço.

**Rosto**
- Olhos, boca, sobrancelhas e bochechas são **adesivos sobre a cabeça**: a superfície dela, um pouco para fora, recortada por um desenho 2D. Acompanham o rosto em qualquer ângulo.
- Empilhe em camadas de 1 a 2 mm: branco, íris, pupila, brilho, cílio. Adesivos não recebem traço automático; o contorno é desenhado como peça.
- **Rosto redondo e simples aproxima do estilo:** bochechas cheias, queixo suave, íris grande, pouco branco, um só brilho, nariz mínimo e sorriso pequeno. Dentes marcados, traço sob os olhos e muito branco dão cara de boneca.
- Sobrancelha com a ponta interna baixa parece raiva. Use um arco leve.
- Para piscar, troque a malha dos olhos abertos pela dos fechados, em arco.
- Pele com sombra quente, não azulada.

**Cabelo**
- As mechas **nascem no topo da cabeça** e escorrem. Mechas que começam todas na mesma altura parecem uma peça rígida.
- Varie largura, desvio lateral, comprimento e direção da ponta. Foram 13 mechas sobre uma massa de base escondida.
- Franja: uma peça só, fundida no topo e separada nas pontas.
- Uma massa única sem mechas vira um bloco. Foi testada e descartada.
- Brilho em manchas suaves numa faixa, só na área iluminada.

**Folhagem:** esferas achatadas em camadas, cobertas por milhares de folhas pequenas. Cada folha usa a direção de luz da **copa**, não a própria; assim a árvore lê como massa, em cinco tons de verde. Sem traço, com filtro de pincel.

**Interior:** use sombra quente nos materiais de dentro. A casa parece iluminada pelo abajur sem precisar de outra luz.

**Chuva e lago:** riscos finos semitransparentes que não projetam sombra; anéis de gota desenhados no material da água; reflexo parcial, sem traço. Céu, morros e margem são pintados no próprio céu.

### Composição
- Reserve uma cor para um único elemento. No piloto, o azul só existe no olho.
- Fundo detalhado atrás do personagem disputa atenção. Aumente a névoa (`haze`) e o raio do pincel naquele plano.
- Exagere a escala do personagem quando ele dividir o quadro com algo muito maior. A proporção real enfraquece a cena.
- Use pouco desfoque de profundidade. Muito desfoque denuncia o 3D.

## Técnicas de movimento

- **Personagem a 12 poses por segundo**, com câmera e fundo a 24. Em `planos.inl`, use `tp = poses({{ini, fim}, ...})` para o personagem e `t` para a câmera; os intervalos listados vão a 24.
- **Movimento rápido a 24.** Batida de asa a 12 ficou picotada: o ciclo durava 0,36 s e tinha só umas 4 poses. Regra prática: menos de 6 poses por ciclo, passe aquele trecho para 24.
- **Transições de posição com pelo menos meio segundo.** Uma subida de 0,25 s a 12 poses virou um pulo visível.
- Antecipação antes da ação e acomodação depois. Movimento mecânico: em etapas curtas, com pequena oscilação no fim.
- Se dois elementos sofrem a mesma causa, atrase o maior. No piloto, a rajada chega ao avião 0,4 s depois.
- **Loop perfeito:** todo movimento completa um número inteiro de ciclos na duração do take, inclusive chuva, ondas, piscadas e som. Meça a emenda: a diferença entre o último e o primeiro quadro deve ser igual à dos quadros vizinhos.
- Gire a base a 24 e anime os gestos (aceno, rabo, orelhas) a 12.
- Tudo é função do tempo: `estado(t)`. Assim qualquer quadro pode ser refeito sozinho.

## Custo medido (M3 Pro)

| Plano | Amostras | Segundos por quadro em 1920×804 |
|---|---|---|
| Aberto, personagem pequeno | 32 | 0,9 a 1,2 |
| Médio, com objeto grande | 32 | 2,5 a 2,8 |
| Close com desfoque | 48 a 64 | 5,0 a 6,2 |

- O piloto de 30 s levou cerca de 35 min. Closes foram 27% dos quadros e metade do tempo.
- 1280×536 levou cerca de 47% do tempo de 1920×804.
- Abaixo de 720 linhas o traço interno fica com menos de 1 pixel. Não julgue linha fina em 480p; use um close.

## Defeitos comuns

| Sintoma | Causa | Correção |
|---|---|---|
| Anéis ou riscos numa superfície lisa | O alfa do vértice guardava outro dado e foi lido como número de peça | Reservar o alfa só para peças ou ignorá-lo naquele material |
| Manchas escuras em peça pequena e curva | Conflito entre os limites de luz e de sombra na borda | Usar o mesmo limite nos dois testes |
| Personagem vira borrão preto ao longe | Linhas internas demais | Ajustar `inkPix` |
| Linha por cima de névoa ou véu | O traço ignora a transparência | Multiplicar pela transmissão do véu |
| Área preta atrás de muitos véus | Limite de camadas transparentes | Aumentar o limite (14 no piloto) |
| Peças finas viram espinhos | Rotação de peças em ângulo rasante para a câmera | Reduzir a rotação ou mudar a câmera |
| Furos ovais numa peça orgânica | A união suave engorda a emenda, e a malha é cortada na caixa da peça | Aumentar a margem da caixa |
| Calombos ao longo de uma mecha | Poucos pontos com união larga | Curva suave com mais pontos e união estreita (`spline`) |
| Linhas verticais numa parede lisa | A parede é feita de blocos com números diferentes | Dar o mesmo número aos blocos |
| Manchas numa articulação | Duas peças com superfícies coincidentes | Deixar uma um pouco menor |
| Peça interna aparece do lado de fora | Volume atravessa a parede ou o cabelo | Afastar ou reduzir a peça e checar os quatro ângulos |
| Logo coberto pelo personagem | Trajetória passa na frente | Checar também os extremos do movimento, não só a pose média |

## Limites

- Não testado: personagem andando ou falando, expressões variadas, adultos, multidão, tecido ou cabelo reagindo ao movimento.
- O traço é uniforme, sem a variação de espessura do desenho à mão.
- Só um visual foi feito: traço fino, duas a três cores e fundo pintado. Outros traços pedem ajuste em `Look.inkW`, `Look.ink`, `Look.brush` e nos materiais.
