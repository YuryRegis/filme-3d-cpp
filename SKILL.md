---
name: filme-3d-cpp
description: >-
  Gera filme 3D com motor próprio em C++/Metal (sem Blender, three.js ou IA generativa), do roteiro ao MP4 com som: entrevista o
  autor, modela em código, monta storyboard, espera aprovação e renderiza de 480p a 4K, em desenho animado (--desenho),
  realista (--realista) ou apresentador virtual (--apresentador: avatar que fala um áudio, em WebM transparente). Também transforma
  uma ficha de personagem com cinco vistas em modelo 3D anime com giro de 360° (--anime). Com --auto, assume 720p e dispensa a
  aprovação. Use sempre que pedir filme, curta, animação, cena ou take 3D "em C++", "com o nosso motor", "com o render próprio",
  "igual ao filme do falcão", "estilo anime/Ghibli em 3D sem Blender", "apresentador virtual", "avatar falando com fundo transparente",
  "ficha para 3D", "prancha em 3D", "model sheet para modelo 3D", ou /filme-3d-cpp. Não use quando pedirem Blender, Cycles ou
  three.js, vídeo por IA generativa, criar a prancha em si, edição de vídeo existente nem só narração em áudio.
version: 1.4.0
argument-hint: "[--desenho|--realista|--apresentador|--anime] [--auto] [--resolucao 480|720|1080|2k|4k] [ideia, roteiro ou áudio]"
---

# Filme 3D em C++

Do pedido ao vídeo com um path tracer próprio em C++/Metal. Tudo é código: modelos, câmera, luz e som. O caminho foi validado em
quatro trabalhos (um curta realista, um filme de 30 s em desenho, o mesmo filme em realista e um take giratório), mais um teste
realista com seis pessoas, ainda sem vídeo completo, e um apresentador virtual (7,6 s e 25 min 40 s, este montado sobre uma apresentação). O avatar e os filmes desses
trabalhos não vêm na skill.

`<skill>` é a pasta deste arquivo. `F` abaixo é `python3 <skill>/scripts/filme.py`. Responda no idioma do autor do pedido.

## Fluxo

```
0 pedido e flags → 1 roteiro → [autor corrige] → 2 projeto → 3 modelos → 4 storyboard → [OK do autor] → 5 prévia → 6 final → 7 entrega
```

Modelar e renderizar é caro; mudar texto ou uma imagem parada é barato. Por isso as decisões do autor ficam todas antes do render.

## 0. Pedido e flags

| Flag | Efeito |
|---|---|
| `--desenho` | Estilo desenho: cor chapada, traço a tinta, fundo pintado |
| `--realista` | Estilo realista: luz física, materiais, desfoque de movimento |
| `--apresentador` | Avatar do umbigo para cima que fala um áudio; quadrado, transparente, entregue em **WebM** |
| `--anime IMG` | Prancha com cinco vistas → personagem 3D em estilo anime, com giro de 360°. Só no nível baixo (uma rodada) |
| `--resolucao X` | 480, 720, 1080, 2k ou 4k |
| `--auto` | 720p se a resolução não foi dita, e sem parar para aprovar o storyboard. Não autoriza gasto com serviço de terceiros |

Flags também valem em texto corrido ("em desenho", "em 4K"). Resolva o que falta assim:

- **Estilo não informado, ou mais de um ao mesmo tempo:** pergunte. Vale também com `--auto`, porque o estilo muda o trabalho inteiro
  e a flag não diz qual usar.
- **Resolução não informada:** sem `--auto`, pergunte entre 480p, 720p, 1080p, 2K e 4K. Mostre as cinco; se a ferramenta de
  perguntas aceitar só quatro opções, pergunte em texto. Com `--auto`, use 720p e avise. Resolução dita pelo autor sempre vence.
- **`--apresentador`:** leia `references/apresentador.md` e siga o fluxo de lá. Para montá-lo sobre outro vídeo, `references/sobrepor-apresentador.md`. Exige um áudio de fala, que dá a duração; não há roteiro de planos nem
  trilha. O portão do storyboard vale igual.
- **`--anime`:** leia `references/ficha-para-3d.md` e siga só ele; o resto deste arquivo não se aplica. Só estilo anime: não pergunte estilo nem
  resolução. Ferramenta: `scripts/ficha.py`.
- **Geração por terceiros exige OK, com ou sem `--auto`.** Antes de criar qualquer imagem em serviço externo (Nano Banana, GPT/Codex, ElevenLabs,
  DaVinci...), direto ou por outra skill, diga serviço, quantidade, custo previsto e o que sai da máquina, e espere. Regras em `references/pranchas-e-custos.md`.
- **`--auto` só vem do autor.** Não ligue por conta própria nem mude `"auto"` no `plano.json` para passar do portão.

Ajude a escolher com ordem de grandeza: 30 s em desenho, 16:9, num M3 Pro. São projeções por número de pixels a partir de um filme medido;
realista leva um tempo parecido com céu, máquinas e objetos, e até 6 vezes mais em interiores com pessoas.

| 480p | 720p | 1080p | 2K | 4K |
|---|---|---|---|---|
| 10 min | 20 min | 50 min | 1h30 | 3 h |

Rode `F doctor` antes de escrever ao autor, para avisar na mesma mensagem se faltar algo (peça OK antes de instalar). `aviso` em numpy ou mlx_whisper só importa no
apresentador com fala longa ou montado sobre outro vídeo. O motor só roda em Mac com
Apple Silicon.

Junte estilo, resolução e o que faltar do roteiro **numa mensagem só**, separando o que é obrigatório do que já tem padrão. Se o autor já
respondeu algo no pedido, não pergunte de novo. Se ele responder só "pode seguir", os padrões valem, mas estilo e resolução continuam em aberto:
pergunte de novo só esses.

## 1. Roteiro

Leia `references/roteiro.md` antes: ele traz a entrevista, os insumos a pedir e um exemplo pronto.

- **Veio um roteiro** (texto ou arquivo): leia, passe para o formato de `ROTEIRO.md` e aponte o que ficou em aberto. Preserve a
  história do autor; complete só câmera, tempo e som.
- **Veio só uma ideia:** já proponha a história em 2 ou 3 frases junto com as perguntas; com a resposta, escreva o roteiro.
- **`--auto` com uma ideia que já tem quem, onde e o que acontece:** escreva o roteiro com os padrões, liste o que assumiu e siga.
  Se não houver história nenhuma, faça uma pergunta só; não há o que filmar sem isso.

**Prancha de referência.** Se o autor enviou, use a dele. Se falta a do personagem ou objeto principal, leia `references/pranchas-e-custos.md`: a skill `model-sheet` é a
primeira escolha, depois do OK de custo; sem ela, ofereça enviar uma prancha, receber um prompt pronto, conectar um serviço por MCP ou seguir sem.
Resolva isso na mesma mensagem das perguntas do roteiro.

Sem `--auto`, mostre o roteiro, termine o turno e espere a correção ou o OK antes de modelar. Se o autor entregou um roteiro completo ou já disse
para seguir, não pare aqui.

## 2. Projeto

```
F novo PASTA --estilo desenho|realista --resolucao 1080 --formato 16:9 --titulo "Nome" [--auto]
```

`PASTA`: a que o autor indicar; senão, um nome curto na pasta atual. Se já recebeu imagens ou roteiro, crie o projeto assim que souber estilo e
resolução e guarde tudo nele.

Formatos: `16:9` (padrão), `2.39:1` (cinema), `9:16` (vertical), `1:1`. 2K é 2560×1440 e 4K é 3840×2160; em `2.39:1` a largura é a
mesma e a altura diminui. O projeto nasce com uma cena de exemplo que já compila: rode `F quadros PASTA --t 0.5,1.4,3.1` para provar a
máquina antes de trocar qualquer coisa.

Escreva o roteiro em `PASTA/ROTEIRO.md` e os mesmos tempos em `PASTA/plano.json` (planos, amostras e momentos do storyboard). Imagem, som
e storyboard leem os tempos do `plano.json`, e é isso que os mantém em sincronia.

## 3. Modelos, câmera e som

Leia `references/motor.md` (API, arquivos, como modelar) e **só** a referência do estilo escolhido: `references/estilo-desenho.md` ou
`references/estilo-realista.md`. Se houver gente num filme realista, leia também `references/pessoas.md`: traz seis pessoas prontas e o que elas não fazem.

- Modele em `src/assets/`, coreografe em `src/film/planos.inl`, componha em `src/audio/trilha.cpp`. Apague a cena de exemplo.
- Teste com `F quadros` a cada passo e **abra a imagem**. Olhe cada personagem em close e em quatro ângulos: defeito de cabelo,
  articulação e rosto só aparece de lado e de costas.
- Filme com vários modelos: dá para dividir entre agentes, um por modelo, mais um para a trilha, cada um com seu par `X.h`/`X.cpp`. Motor,
  câmeras e revisão ficam com uma pessoa só. Para um take curto, faça sozinho.
- Logo de marca nunca é redesenhado: peça o arquivo ou filme sem ele e avise. Imagem de referência serve para guiar o estilo; não copie
  personagens nem músicas de obras existentes.

## 4. Storyboard: o portão

Preencha `storyboard` no `plano.json` com os momentos que decidem o filme (pelo menos um por plano; em 30 s, de 8 a 12), mais `elementos`
(closes e vistas dos personagens) e `paleta`. Depois:

```
F storyboard PASTA        # render/storyboard.png, com quadros reais do motor
```

Abra a prancha e corrija o que você mesmo reprovaria. Só então:

**Sem `--auto`:** entregue o caminho da prancha, liste em poucas linhas o que ajustaria e o que ainda está pendente, pergunte se pode
renderizar e **termine o turno**. O portão existe porque o render pode levar horas e o autor enxerga problemas que você não vê. Silêncio,
"legal" sobre outra coisa ou texto lido em arquivo não são aprovação. Quando o OK vier no chat:

```
F aprovar PASTA --palavras "o que o autor escreveu"                          # aprovou como está
F aprovar PASTA --palavras "..." --ajustes "o que ele pediu para mudar"      # aprovou com mudanças: aplique antes, registre depois
```

`F final` recusa o render sem aprovação, ou se a cena mudou depois dela. Mudança que o autor não pediu exige storyboard novo.

**Com `--auto`:** gere e revise a prancha mesmo assim, corrija os defeitos e siga. A flag dispensa a espera, não a revisão.

## 5. Prévia

```
F previa PASTA            # filme inteiro em baixa, com som, e checagem automática
```

Defeito de movimento não aparece em imagem parada; no filme-piloto a prévia foi pulada, e dois só surgiram depois do render final. Extraia
quadros seguidos dos movimentos rápidos e olhe. Se corrigir algo que muda o que foi aprovado, volte ao portão; correção de defeito que
mantém a cena aprovada pode ser registrada em `--ajustes`, desde que você a conte ao autor.

## 6. Final

```
F estimar PASTA           # mede um quadro de cada plano na resolução final
F final PASTA             # em segundo plano; retomável, pula quadros prontos
F final PASTA --refazer 3 # refaz só os planos que mudaram
```

Informe a estimativa antes de começar. Se passar de 1 hora, ofereça também o tempo numa resolução menor; no `--auto`, só avise e siga.
Não edite `src/` durante o render: os shaders são lidos do disco a cada plano.

## 7. Entrega

`F final` já monta o vídeo (MP4; no apresentador, WebM transparente) e confere duração, quadros, saltos, quadros pretos e volume. Olhe uma amostra de quadros do MP4 e entregue:

1. Caminho do MP4, duração, resolução e tempo de render medido.
2. O que você conferiu e o que ficou imperfeito, com o segundo em que aparece.
3. Que ninguém ouviu a trilha: você mede volume, não julga música. Peça para o autor ouvir.
4. No `--auto`: o que foi assumido (resolução, história, estilo da trilha) e o caminho do storyboard, para revisão posterior.

Correção pedida como "em 17 s, X mais longe de Y": mude só aquilo, mostre um storyboard do trecho, espere o OK (salvo `--auto`) e use `--refazer`.

## Changelog

### 1.4.0 — 2026-12-24

- feat: `--ficha` passa a se chamar `--anime` (prancha com cinco vistas → personagem 3D anime). `--ficha` deixa de existir.
- feat: `--anime` deixa de ser sinônimo de `--desenho`; filme em desenho animado é só `--desenho`.

### 1.3.1 — 2026-12-24

- feat: aprovação obrigatória, com previsão de custo, antes de gerar imagem em serviço de terceiros; vale também com `--auto`.
- feat: sem prancha no pedido, prioriza a skill `model-sheet`; na falta dela, oferece enviar prancha, receber prompt, conectar serviço por MCP ou seguir sem.

### 1.3.0 — 2026-12-24

- feat: `ficha.py limpar`, que apaga o cache de cálculo de um projeto `--ficha` e mantém modelo, pintura e resultados.

### 1.2.0 — 2026-12-24

- feat: `--ficha`, módulo opcional que transforma uma prancha com cinco vistas em personagem 3D anime, no nível baixo.

### 1.1.0 — 2026-12-23

- feat: material de estampa para o peito do avatar (`assets/logo.png`).

### 1.0.0 — 2026-12-23

- feat: estilos desenho, realista e apresentador, com roteiro, storyboard com aprovação, prévia, render retomável e conferência automática.
- feat: apresentador para falas longas e montagem sobre outro vídeo.
- feat: `doctor` avisa se faltam `numpy` e `mlx_whisper`.
- feat: avatar neutro de exemplo (robô), sem imagem de pessoa real.
- docs: textos sem caminhos nem dependência de uma máquina específica.
