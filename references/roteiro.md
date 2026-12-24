# Roteiro: entrevista, insumos e formato

## Entrevista

Pergunte só o que o pedido não respondeu, tudo de uma vez e em dois blocos: **obrigatórias** (estilo e resolução, mais a história se não veio) e
**opcionais**, em poucas linhas, já com a sua proposta para cada uma. Agrupe os itens opcionais; ninguém responde a uma lista de doze perguntas.

| Pergunta | Obrigatória? | Padrão, se não vier |
|---|---|---|
| O que acontece, em 1 a 3 frases, e **como termina**? | Sim | Propor uma história curta e esperar o OK |
| Quem é o personagem ou objeto principal? Tem imagens (frente, lado, costas, 3/4)? | Sim, o quem | Sem prancha: seguir `references/pranchas-e-custos.md` |
| Estilo: desenho ou realista? | Sim | Nenhum: perguntar |
| Resolução: 480p, 720p, 1080p, 2K ou 4K? | Sim, salvo `--auto` | 720p no `--auto` |
| Tem de 1 a 3 imagens do visual que quer? | Recomendada | Usar o visual padrão do motor |
| Que sentimento deve ficar no fim? | Recomendada | Tirar da história |
| Duração e formato? | Não | 30 s, 16:9 |
| Lugar, hora do dia, clima? | Não | Tirar da história |
| Aparece marca? | Só se couber | Sem marca. Se aparecer: logo em SVG e cores oficiais |
| Som? | Não | Trilha original sintetizada, sem voz nem texto |
| O que não pode aparecer? | Recomendada | Sem restrição; o storyboard é a segunda chance |
| É estudo interno ou vai ser publicado? | Só se houver marca ou imagem de terceiros | Tratar como interno e avisar |

Guarde as imagens em `referencias/` e olhe todas antes de escrever.

## O que faz um roteiro servir ao motor

- **Uma ideia por plano e uma emoção por plano.** Plano sem motivo sai.
- **Tempo exato.** Cada ação e cada som tem o segundo em que acontece. A 24 fps, use tempos que caiam em quadro inteiro (múltiplos de
  1/24; meios e quartos de segundo servem).
- **Diga como, não só o quê.** "Vira a cabeça em dois tempos: gira, corrige" dá para animar; "olha para o avião" não.
- **Ritmo:** planos de 3 a 7 s. Reserve o mais longo para o momento central. Em 30 s, de 5 a 7 planos.
- **Caiba no motor.** Já provados: voo, objetos rígidos e articulados, criança acenando e piscando, animal parado, árvore, interior, água, chuva,
  nuvens. **Não provados:** andar, falar, multidão, tecido e cabelo reagindo ao movimento. Se a história depender deles, avise e proponha
  outro enquadramento (close, silhueta, corte antes do passo).
- **Custo:** closes e interiores custam várias vezes um plano aberto. Conte com isso ao distribuir a duração.

## Formato do `ROTEIRO.md`

O projeto já nasce com o modelo. Seções: história em uma frase, personagens, luz e cor, arco, tabela técnica, continuidade, som, assumido.

## Exemplo (condensado do filme-piloto de 30 s)

> **História:** no fim da tarde, um falcão-robô voa sozinho sobre as nuvens até encontrar o avião que tem as cores dele, e os dois seguem
> lado a lado para o sol.
> **Arco:** solidão (1) → revelação (2) → encontro (3) → **companhia (4)** → reconhecimento (5) → partida (6)
> **Cor:** tudo quente; o olho é o único azul do filme, então o olhar vai para ele.

| # | Início–fim | Plano e câmera | Ação (como) e emoção | Som (tempo exato) |
|---|---|---|---|---|
| 1 | 0–4,5 | Grande geral, 28 mm, travelling lento | Abre do preto (0–1). Silhueta entra pela esquerda, duas batidas de asa (2,2 e 2,5) e planeia. *Solidão* | Vento; batidas em 2,2 e 2,5 |
| 2 | 4,5–9 | Close, 100 mm, corre da asa à cabeça | Penas ajustam em sequência (5,2–6,2). A junta gira e trava (6,6). O olho acende (7,8). *Surpresa: é uma máquina* | Cliques 5,2–6,2; motor em 6,6; tom em 7,8 |
| 4 | 14–21,5 | 3/4 dianteiro, 40 mm, órbita de 35° | **Plano principal.** A mesma rajada balança o falcão (17,0) e depois o avião (17,4). *Companhia* | Tema completo em 14,0; rajada em 17,0 |
| 6 | 25–30 | Geral por trás, 35 mm, câmera parando | Recolhe as asas (25,3), bate forte (25,8) e planeia para o sol. Escurece (28,6–30). *Partida* | Batidas a cada 0,36 s; tema resolve em 27,5 |

Repare: o personagem é apresentado como silhueta antes de ser revelado, o elemento maior reage depois do menor, e o som tem o mesmo relógio da imagem.
