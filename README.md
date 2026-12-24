# filme-3d-cpp

Skill do [Claude Code](https://claude.com/claude-code) que gera filmes 3D com motor próprio em C++/Metal, do roteiro ao vídeo com som. Não usa
Blender, three.js nem IA generativa de vídeo: modelos, câmera, luz e trilha são código.

## O que ela faz

| Flag | Resultado |
|---|---|
| `--desenho` ou `--anime` | Filme em desenho animado: cor chapada, traço a tinta e fundo pintado (MP4) |
| `--realista` | Filme com luz física, materiais e desfoque de movimento (MP4) |
| `--apresentador` | Avatar que fala um áudio, com fundo transparente (WebM). Traz um robô de exemplo |
| `--ficha IMAGEM` | Personagem 3D em estilo anime, com giro de 360°, a partir de uma prancha com cinco vistas |

Antes do render final, a skill monta um storyboard e espera a sua aprovação. `--auto` pula essa parada e assume 720p.

**Imagens por serviços de terceiros:** a skill nunca gera imagem em serviço externo (Nano Banana, GPT, ElevenLabs etc.) sem o seu OK. Antes, ela informa o
serviço, a quantidade, o custo previsto quando for possível estimar e o que sai da sua máquina. Isso vale também com `--auto`.

**Prancha de referência:** se você não enviar uma, a skill usa a `model-sheet`, quando instalada. Sem ela, você escolhe entre enviar uma prancha, receber um
prompt pronto, conectar um serviço por MCP ou seguir sem prancha.

## Requisitos

- Mac com Apple Silicon
- Ferramentas de linha de comando do Xcode: `xcode-select --install`
- ffmpeg
- Python 3 com Pillow
- Apresentador com fala longa ou sobre outro vídeo: `numpy` e, para transcrever, `mlx_whisper`
- `--ficha`: cerca de 1 GB de bibliotecas Python, instaladas num ambiente separado por `scripts/ficha.py instalar`

## Instalação

```bash
git clone https://github.com/YuryRegis/filme-3d-cpp.git ~/.claude/skills/filme-3d-cpp
python3 ~/.claude/skills/filme-3d-cpp/scripts/filme.py doctor
```

Abra uma sessão nova do Claude Code depois de instalar.

## Uso

```
/filme-3d-cpp --desenho em 480p: um barquinho de papel desce um riacho na chuva
/filme-3d-cpp --realista em 720p: um farol acende ao entardecer
/filme-3d-cpp --apresentador em 480p, usando o áudio fala.mp3
/filme-3d-cpp --ficha personagem.png
```

## Estrutura

| Pasta | Conteúdo |
|---|---|
| `SKILL.md` | Fluxo que o Claude segue, flags e histórico de versões |
| `references/` | Guias por estilo, roteiro, motor, pessoas, apresentador, ficha, pranchas e custos |
| `scripts/` | Comandos: projeto, storyboard, prévia, render, fala, montagem e ficha |
| `assets/motor/` | Motores de render: desenho, realista e apresentador |
| `assets/pessoas/` | Seis pessoas realistas de exemplo |
| `assets/ficha/` | Módulo que transforma a prancha em modelo 3D |
| `assets/exemplos/` | Cena giratória em desenho |

## Limites

- Só foi testada em um Mac com Apple Silicon.
- `--realista` com pessoas chega a uma animação de cinema simples, não a uma filmagem.
- `--ficha` só tem o nível baixo: uma rodada, com defeitos esperados no rosto, nas mãos e nas mangas. Logo ou estampa sai espelhado em parte
  do giro. O personagem não tem esqueleto nem entra nos filmes do motor C++.
- Um personagem novo para o apresentador precisa ser modelado; o pacote traz só o robô.

## Licença

Copyright (C) 2026 Yury Regis

Distribuído sob a [GNU General Public License, versão 3](LICENSE) (`GPL-3.0-only`). Você pode usar, estudar, modificar e distribuir. Se distribuir
este código ou uma versão modificada, mantenha os avisos de autoria e ofereça o código-fonte sob a mesma licença. Sem garantia de nenhum tipo.
