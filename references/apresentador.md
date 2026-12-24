# Estilo apresentador (`--apresentador`)

Avatar em estilo animação de cinema, do umbigo para cima, que fala um áudio gravado e entra **por cima de outro vídeo**. Quadrado, 30 quadros por
segundo, fundo transparente, base em degradê. Validado em 480×480 com uma fala de 7,6 s e outra de 25 min 40 s.

Para colocá-lo sobre um vídeo que já tem a mesma fala, siga `references/sobrepor-apresentador.md`.

## O que pedir

| Item | Regra |
|---|---|
| Áudio da fala | Obrigatório. Ele define a duração. Só texto? Peça a gravação |
| Resolução | Pergunte, como nos outros estilos. Para sobrepor num canto, 480 basta |
| Personagem | O que vem pronto (robô neutro, com o rosto num visor) ou outro. Para outro, peça a ficha (sem ela, `pranchas-e-custos.md`): frente, 3/4, perfil, costas, expressões, roupa |
| Logo da roupa | Arquivo oficial, PNG com fundo transparente. Nunca redesenhe. O autor fornece |

O robô serve para provar o fluxo, para rascunho e como apresentador sem marca. Para um personagem próprio, reescreva `src/assets/avatar.cpp` e
`mat_avatar.h` mantendo o contrato `avatar.h`: boca, gestos, câmera, luz e transparência continuam valendo. É a parte mais cara do trabalho: um
humano estilizado levou várias rodadas de correção no rosto. Não aproveite os personagens de `assets/pessoas`, que são de outro estilo.

**Logo no peito:** copie o PNG oficial para `PASTA/assets/logo.png` e o robô já sai com ele; sem `logo.png`,
a placa fica lisa. Numa camiseta modelada por você, use o mesmo material: `kind = 101` em `mat_avatar.h` projeta a arte de frente no tecido, com
centro e largura em `p0`. Na validação, a camiseta preta usou o logo branco com 78 mm de largura, no peito direito do personagem, centro em
x = -0,088 m e y = 1,362 m. Arte branca só funciona sobre fundo escuro ou de cor forte.

**Pessoa real só com autorização dela**, e nunca para dizer algo que ela não aprovou.

## Saída

**WebM (VP9 com alfa) é o único formato de entrega**, por decisão do autor: mantém a transparência e é leve (1,2 MB contra 39 MB). O MOV ProRes 4444
foi reprovado; não gere. MP4 não guarda transparência: só faça um, sobre um fundo, se o autor pedir para conferir, e diga que não serve para sobrepor.

Ao reler um WebM no ffmpeg, ponha `-c:v libvpx-vp9` antes do `-i`; o decodificador padrão ignora o alfa e parece que ele se perdeu.

## Fluxo

```
F novo PASTA --estilo apresentador --audio fala.mp3 --resolucao 480   # duração vem do áudio
F fala PASTA            # render/fala.png: espectro, 1 s por linha; trechos com voz e impressão do áudio
                        # escreva src/film/fala.h (boca) e src/film/gestos.h (gestos), e os momentos em plano.json
F storyboard PASTA      # ficha ao lado do 3D, momentos, boca por som, quatro fundos -> pare e espere o OK
F previa PASTA          # movimento, em baixa
F final PASTA           # render/<titulo>_<resolucao>.webm
```

Sem trilha: o som é a própria fala. `fala.h` começa com `// AUDIO: <impressão>`; se o áudio mudar, storyboard e final recusam até a boca ser refeita.
As tabelas que vêm no projeto são **só exemplo de escrita**: refaça todos os tempos para o seu áudio.

## Boca

Cada linha é o instante em que a boca **chega** na forma: `{t, mand, bico, larga, fecha, morde, lingua, dentes}`, de 0 a 1.

| Som | Forma |
|---|---|
| A | mand .60 a .85, larga .1 a .4 |
| É, E | mand .40 a .60, larga .35 a .45 |
| I | mand .15, larga .70 a .75, dentes .5 |
| Ó | mand .65, bico .60 |
| O, U | mand .20 a .40, bico .70 a 1 |
| M, B, P | fecha 1, em duas linhas separadas por 44 ms. Sem segurar, o fechamento cai entre dois quadros e some |
| F, V | mand .10, morde 1 |
| T, D, N, L | mand .10 a .16, lingua 1 |
| S, Z, CH, J | mand .10, dentes .7 a .8; CH e J com bico .60 |

- Tempos: palavras por transcrição local ajudam a localizar, mas erram décimos. Acerte cada som no espectro: vogal é faixa forte, S e CH são chiado no
  alto, M/B/P são silêncio curto ou queda.
- A boca antecipa o som em 35 ms (`AVANCO`). Não some esse valor na tabela.
- Tire sorriso durante bico e fechamento, senão o U vira sorriso e o P não fecha. Isso já está em `pose()`.
- Você não ouve o resultado. Peça ao autor para julgar a sincronia e dizer em qual palavra parece fora.

### Fala longa (mais de uns 20 s): boca e gestos gerados

Marcar som a som não escala. Com um Python que tenha `numpy` e `mlx_whisper` (o `doctor` confere). O script não usa a rede: o modelo
`mlx-community/whisper-large-v3-turbo` precisa ter sido baixado uma vez, com OK do autor.

```
python boca.py PASTA                 # transcreve em trab/palavras.json, alinha cada som ao áudio, grava fala.h e voz.h
python boca.py PASTA --so-tabela     # depois de corrigir nomes em palavras.json
python3 coreografia.py PASTA         # gestos e expressões -> coreografia.h
cp <skill>/assets/motor/apresentador/gestos_longos.h PASTA/src/film/gestos.h
```

- **Peça o roteiro escrito.** Texto exato, de preferência na grafia falada ("sí-éle-ai"), com os tempos do Whisper, dá boca melhor que a transcrição.
  Palavra estrangeira sem grafia falada: `"pronuncia": {"labs": "l E b s"}` em `plano.json`.
- `trab/tons.json` leva o tom de cada trecho (`warmly`, `curious`…) para a expressão; `trab/gestos_fixos.json` prende gestos, como o aceno no "oi".
- Comparado aos tempos marcados à mão e aprovados: atraso 0 ms, correlação .87 nos fechamentos e .75 a .79 nas aberturas.
- Confirme o áudio com o autor antes de gerar: duração e primeira frase. Já se perdeu uma rodada com o arquivo errado.
- 96 amostras em 480 ficam quase iguais a 256 e custam menos da metade. Dois processos em paralelo não rendem mais.
- **Diga o prazo antes:** cerca de 0,6 s por quadro, ou 17 min de render por minuto de fala. Os 25 min 40 s levaram 7h26, com o Mac na tomada e a tampa
  aberta. O render retoma de onde parou.
- Antes do render longo, assista a três trechos curtos em rascunho (começo, meio e fim) e entregue ao autor um trecho com som assim que houver quadros.
- Em 26 min, um gesto a cada 6 s em média, com pausas, bastou: 260 gestos presos à fala.
- Medido no vídeo longo: lábios fechados em 114 de 114 sons P, B e M, e boca adiantada cerca de 20 ms, sem deriva.

## Gestos

- Poucos: três em 7,6 s (aceno, mãos abertas, convite). Entre eles, braços soltos com respiração, cabeça viva e piscadas a cada 1,3 a 2,2 s.
- O gesto chega junto da sílaba forte e desce 12 mm nela. A segunda mão sai um pouco depois; gesto espelhado parece robô.
- `Braco` diz onde está o punho, para onde vão os dedos e para onde olha a palma; o cotovelo é calculado. Confira pulso e lateral da mão em close
  em vários instantes do gesto: antebraço largo no pulso e calombo junto ao mindinho foram apontados pelo autor.
- Sobrancelha grossa e baixa parece brava falando: `franze` negativo e sobrancelha levemente erguida resolvem.

## Rosto fiel à ficha

O rosto levou várias rodadas; estas regras teriam poupado a maioria:

1. **O recorte de comparação tem de conter o rosto inteiro, com o queixo.** O primeiro cortava o queixo, e toda a proporção saiu errada.
2. **Meça, não estime.** Ponha a ficha em `referencias/ficha.png`, renderize com `--neutro --t 0 --zoom 3.9 --cy 1.66`, deixe as duas
   imagens na mesma escala (orelha a orelha) e desenhe os mesmos contornos por cima das duas. De frente, o alvo foi erro de até 2 px em 700.
3. **Olho:** meça íris, pupila, pálpebras e brilho separados. Pupila preta com borda nítida, senão some na íris castanha.
4. **Confira 3/4 dos dois lados.** Um vazio sob a maçã do rosto, bom de frente, virou uma protuberância em 3/4.
5. **Revisor independente:** quando o autor diz que não bate e você não vê, peça a outro agente as medidas, sem contar a sua opinião.
6. **Dúvida de gosto vira prancha:** ficha, atual e variações lado a lado, em 3/4, de frente, piscando e no tamanho final. Na validação, o autor
   escolheu assim um olho 30% mais aberto, com íris e pupila originais.
7. O que o autor aprovou fica congelado: guarde cópia e compare depois de cada mudança.

## Transparência

- `look.user[3]` = (início do degradê, fim, 0, 1 liga o fundo transparente), em fração da altura. O PNG sai com alfa direto.
- Só o motor desta pasta faz isso. Lentes de óculos são atravessadas sem sortear reflexo; sorteando, elas abriam furos no alfa.
- Confira sempre sobre xadrez, branco, preto e uma cor forte. Franja clara ou escura só aparece em um deles.
- O contorno iluminado por trás ajuda o avatar a se destacar de qualquer vídeo.

## Custo medido (M3 Pro)

480×480 com 256 amostras: 1,3 a 1,6 s por quadro, cerca de 6 min para 7,6 s. Com 96: 0,6 s por quadro. A sombra da manga no braço fica um pouco mais
granulada, o que some quando o avatar é reduzido num canto. Em destaque e em fala curta, use 256.

## Limites

- Só de frente, com giros leves; parado no lugar. Não anda, não segura objeto, não aparece abaixo do umbigo.
- Mãos que descem atravessam o degradê e ficam semitransparentes por um instante; sobre fundo branco aparece mais. Prefira gestos acima da cintura.
- Aro fino de óculos pode cintilar em 480. 
- O robô é novo: passou por testes curtos, sem uma fala longa completa. O fluxo longo foi validado com um avatar humano que não vem na skill.
