# Motor e projeto

## Arquivos do projeto

```
plano.json            tempos, resolução, formato, amostras, storyboard, elementos, paleta
ROTEIRO.md            roteiro para gente
src/assets/           cena.h (contrato), cena.cpp (modelos), mat_cena.h (materiais), mat_ceu.h (céu, só no desenho), sdf.h (modelador)
src/film/planos.inl   coreografia e câmera de cada plano
src/film/filme.cpp    ponto de entrada e funções de movimento; raramente muda
src/film/tempo.h      GERADO do plano.json
src/audio/            som.h (sintetizador), trilha.cpp (partitura e efeitos)
src/engine/           motor; não editar durante um filme
render/               saídas
```

`plano.json`: os planos cobrem o filme sem buracos (`fim` de um = `ini` do próximo). `amostras` por plano: desenho 32 aberto, 48 a 64 close com
desfoque; realista 48 externa, 72 interior.

```json
"planos": [{"n": "1", "ini": 0, "fim": 4.5, "amostras": 32}],
"storyboard": [{"t": 2.5, "plano": "1", "titulo": "Solidão", "acao": "Silhueta sobre as nuvens.", "som": "Vento"}],
"elementos": [{"imagem": "render/menina_frente/q00000.png", "legenda": "Menina, de frente"}],
"paleta": [{"nome": "Ouro do sol", "cor": "#FFE3A0"}]
```

Vários momentos no mesmo plano: use `2A`, `2B`. `F quadros PASTA --nome X` grava `render/X/q*.png` e a folha `render/X.png`.

## Convenções

- Metros, Y para cima, mão direita. Mantenha a cena perto da origem: longe dela a precisão cai e tudo treme.
- **Tudo é função do tempo.** `estado(t)` não guarda memória, então qualquer quadro sai sozinho e em qualquer ordem. Sorteio só com semente fixa.
- Em `planos.inl`: `n` plano (de 0), `u` segundos no plano, `D` duração, `k` 0 a 1, `t` tempo do filme, `c` câmera, `s` estado.
- Movimento: `ease`, `bump` (sobe e desce), `spring` (passa do ponto e acomoda), `wob` (respiração), `mao` (câmera viva), `lente(mm)`.
- Cores são lineares: use `hex(0xRRGGBB)`.
- `Mesh`, `Material`, `Scene`, `Camera`, `Look`: leia `src/engine/scene.h`, que é curto. Nos shaders: `src/engine/shade_common.h`.

## Modelar

- **Orgânico (`sdf.h`):** peças por campo de distância (`ell`, `sph`, `rcone`, `rbox`, união suave `smin`), adicionadas com `Parts::add` ou
  `Parts::chain` (tubo por pontos; `spline()` suaviza) e convertidas por `build()`. O passo da malha é o `h` de cada peça: menor nos detalhes.
- **Rígido:** `boxM`, `latheM` (torno) e `Mesh::grid` (superfície por função).
- **Estático** (`addStatic`) é enviado uma vez e pode ser repetido milhares de vezes com `add`. **Dinâmico** (`addDynamic` + `setDynamic`) refaz a
  malha a cada quadro, com `parallelFor`. Prefira mover peças rígidas por matriz.
- **Materiais:** `cenaModulos()` lista os módulos. O de posição *i* (a partir de 1) usa `mat_<nome>.h`, define `shade_<nome>()` e recebe
  `Material.kind` de `100*i` a `100*i+99`. `ceu` não conta: só define `skyPaint`. Prefixe funções com o nome do módulo; em Metal não há lambda nem
  recursão.
- **Vários modelos:** um par `X.h`/`X.cpp` mais `mat_X.h` por modelo. Todo `.cpp` de `src/assets/` compila sozinho. `X.h` é o contrato: feche-o
  antes de dividir o trabalho.
- **Texturas do autor:** `s.addTexture(caminho)` e `Material.tex`.

## Som

`trilha.cpp` usa segundos absolutos e `PLANO_INI[i]`. Prontos em `som.h`: `renderLine` (linha melódica: cordas, flauta, clarinete), `pianoNote`,
`harpNote`, `celestaNote`, `bellNote`, `pizzNote`, `modal` (corpos percutidos), `noiseHit`, `wingBeat`, `rustle`, `servo`, reverb `fdn`, medição
`lufs` e `limiter`. Componha original, com alvo de -15 LUFS. Voz gravada entra depois, misturada com ffmpeg.

## Exemplos de código

- `<skill>/assets/exemplos/take_giratorio.cpp` e `mat_toon.h`: criança, gato, árvore, casinha mobiliada, lago e chuva, em desenho. O rosto e o
  cabelo da menina foram aprovados pelo autor: são o ponto de partida para personagem humano. É código do motor antigo (kinds 500 a 508, um
  arquivo só): copie as funções, não o arquivo.
- `<skill>/assets/pessoas/`: seis pessoas realistas com expressões e luz de estúdio; ver `references/pessoas.md`.

## Armadilhas

| Sintoma | Causa | Regra |
|---|---|---|
| Shader muda no meio do render | O Metal é compilado do disco a cada plano | Não editar `src/` durante o final |
| Prazo errado | Extrapolar de um plano leve | `F estimar` mede todos os planos |
| Câmera dentro de um objeto | Posição escolhida só por números | Um quadro por plano antes de animar |
| `P1 com tamanho diferente` | Malha do fim do obturador com outra contagem | Mesmo número de vértices nas duas |
| Erro no shader | Mensagem aponta linha do arquivo expandido | Ver `build/kernel_expanded.metal` |
