# Estilo realista

Path tracing com céu, sol, nuvens volumétricas, névoa, desfoque de foco e de movimento.

## Imagem

- **Luz primeiro.** Sol baixo (5 a 20 graus) lateral ou contra a câmera desenha a forma. `Look`: `sunDir`, `sunCol`, cores do céu (`skyZen`,
  `skyHor`, `skySun`, `skyAnti`), nuvens (`coverage`, `cloudBase`, `cloudTop`), névoa (`fogDensity`) e `exposure`.
- **Material com variação.** Cor, rugosidade e relevo mudam em mais de uma escala (`fbm`, `bumpObj`, `noiseGrad`). Superfície uniforme parece
  plástico. Apague o detalhe fino com a distância usando `h.pix`, ou ele cintila.
- **Pele, cera e folhas** deixam passar luz: `sss` e `sssR` para pele, `trans` para folha, pena e tecido.
- **Pessoas:** leia também `references/pessoas.md`; há seis modelos prontos para partir deles.
- **Interior:** `AreaLight` nas janelas e luminárias. A câmera expõe para o rosto.
- **Lente com motivo:** 24 a 35 mm para lugar, 50 mm para convívio, 85 a 135 mm para emoção, com `fstop` baixo.
- **Desfoque de movimento** já está ligado. `emit` recebe o início e o fim do obturador. Meio quadro (180 graus) borrou o corpo inteiro numa
  rajada; O padrão agora é `.22` de quadro (`src/film/filme.cpp`), com asas fluidas e corpo nítido. O fim do obturador não pode passar de um corte.

## Céu acima das nuvens (receita testada num filme de 30 s)

Mar de nuvens abaixo dos heróis, que ficam perto da origem, em golden hour:

```cpp
l.sunDir = norm(v3(-.76f, .13f, .60f)); l.sunCol = v3(10.6f, 5.7f, 2.6f);
l.skyZen = v3(.27f, .23f, .31f); l.skyHor = v3(1.15f, .46f, .15f); l.skyAnti = v3(1.0f, .53f, .34f); l.skySun = v3(3.5f, 1.40f, .36f);
l.cloudBase = -1500; l.cloudTop = -110; l.coverage = .80f; l.cloudScale = 5200; l.cloudDetail = .6f; l.extinction = .035f; l.cloudAmb = .80f;
l.cloudOff = v2(3000 - 60 * t, 900);              // heróis voam para -X: o mundo passa para +X
l.user[1] = v4(1, 1, 1, .42f);                    // liga o relevo do mar de nuvens
l.exposure = .60f; l.contrast = 1.20f; l.saturation = 1.08f;
```

- **Nuvem de onde algo sai:** `l.user[0] = v4(centro, .22f)` e `l.user[1] = v4(raios, relevo)`. Um raio de 60 a 120 m esconde um avião inteiro.
  Mova o centro com o tempo e confira o quadro em que o objeto desponta contra a deixa do som.
- **Nuvem iluminada de frente fica chapada** só com espalhamento de luz. O relevo (`user[1].w > 0`) sombreia cada lado do volume e resolve.
- **Lado oposto ao sol:** sai malva e frio por padrão. Se o filme é golden hour, aqueça `skyAnti`.
- **Branco creme demais:** o sol está saturado. Suba o azul de `sunCol` antes de mexer no material.

## Modelo a partir de referência

- **Reaproveite esqueleto e coreografia, refaça forma e material.** O personagem de um filme em desenho virou realista sem mudar pose nem câmera.
- **O que separou de brinquedo:** placas com espessura e borda arredondada, parafusos e emendas, verniz sobre a pintura, metal usinado,
  desgaste discreto. Prenda o padrão à pose de repouso, ou ele escorrega quando o personagem se mexe.
- **Compare em recortes lado a lado** com a referência, no mesmo ângulo, e corrija primeiro a silhueta, depois o material. Bico, nariz e proporção
  do olho denunciam mais que textura.
- **Avalie na luz do filme e em luz neutra:** a do filme muda as cores, a neutra mostra se a pintura está certa.
- **Logo:** use o arquivo oficial. Se só houver a imagem de referência, extraia a arte dela, sem redesenhar, e diga até que tamanho ela aguenta.
- **Modelos em paralelo:** cada agente numa cópia do projeto, com contrato (`.h`) congelado. Entregue a luz final cedo, para ninguém ajustar
  material na luz errada.

## Movimento

- Tudo a 24, contínuo. As 12 poses por segundo são do desenho. Olhos lideram, a cabeça segue uns 4 quadros depois. Antecipação antes, acomodação depois.
- Objetos pesados entram devagar e reagem depois dos leves.
- Aves: cabeça estável, corpo se move em volta dela. Pouso: freia, estende os pés, toca, equilibra, recolhe.

## Custo medido (M3 Pro, 1920×804)

| Cena | Amostras | Segundos por quadro |
|---|---|---|
| Céu, personagem, objeto ao longe | 48 | 0,8 a 1,7 |
| Objeto grande de perto | 48 | 3,6 |
| Robô de 650 mil triângulos, avião e mar de nuvens | 48 | 1,0 a 1,5 |
| Close do mesmo robô, com foco curto | 48 | 2,2 a 2,7 |
| Paisagem com vegetação | 48 | 3,4 a 5,0 |
| Interior com pessoa | 72 | 10 a 17 |
| Pessoa em estúdio, rosto a 640×640 | 64 | 1,6 a 2,7 |

- Filme inteiro de 30 s, céu e máquinas, em 1148×480 com 64 a 96 amostras: **12 min**. Por ser barato em 480p, ele substitui a prévia.
- O tempo cresce quase junto com pixels e com amostras. Com um terço das amostras, o interior caiu de 17,8 para 6,4 s, com granulado visível.
- Reduzir rebatimentos de 6 para 4 rende só 5%. Pessoa em cena pesa 31% e luzes de área, 23%.
- Interiores são o gargalo: encurte esses planos no roteiro antes de cortar qualidade.

## Limites

- **Máquinas convencem mais que pessoas.** Metal, pintura e vidro chegam perto de filmagem; pele e cabelo, não.
- Nuvem muito perto da câmera ainda mostra estrias verticais leves.
- Aves e asas cruzam o que está atrás: confira o logo quadro a quadro em batidas e rajadas.
- **Rosto humano fica com cara de animação de cinema, não de filmagem.** Avise o autor antes de modelar. Close funciona com a luz de
  `references/pessoas.md`; se ele quer filmagem, prefira silhueta, plano médio ou reflexo no vidro.
- Pálpebra e pele precisam de material próprio: a pálpebra com a textura do corpo já pareceu madeira.
