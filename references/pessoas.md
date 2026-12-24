# Pessoas no estilo realista

Leia só se o filme tiver gente. Vem de seis personagens (menina, menino, mulher, homem, idosa, idoso) modelados a partir de fichas de referência,
girando 360 graus e mudando de expressão.

## O que prometer ao autor

- O resultado é **animação de cinema, não filmagem**. Diga isso antes de modelar. Idosos convencem mais (rugas, barba e óculos dão detalhe);
  crianças e jovens, menos, porque a pele lisa expõe qualquer erro de forma.
- Peça uma ficha por pessoa: frente, 3/4, perfil, costas, expressões, roupa e detalhes. Sem perfil e costas, o giro vira invenção.

## Biblioteca pronta

`<skill>/assets/pessoas/` traz as seis pessoas, com rosto, corpo vestido, cabelo, expressões e luz de estúdio. Num projeto realista novo:

```
cp -R <skill>/assets/pessoas/. PASTA/       # troca a cena de exemplo por uma com pessoas
```

- `pessoa.h` é o contrato: `Quem`, `Pose` (expressão, giro da cabeça, respiração) e `humor()` com sete expressões que `mistura()` combina.
- Mantenha `rosto`, `corpo`, `cabelo` como os três primeiros módulos: os kinds 100, 200 e 300 estão fixos no código. Os do filme entram depois.
- Para outra pessoa, mude `medidas()`, a tabela do rosto, as cores e a roupa. Mudou o tom da pele do corpo (`PELE`), mude `ROSTO_CORPO`.
- **Só fazem pose em pé.** O corpo respira e balança; não anda, não senta e não move braços nem mãos. Ação corporal exige esqueleto novo.
- As roupas e estampas são as do teste. Se o autor trouxer ficha própria, refaça a roupa.

## Ordem de trabalho

1. **Contrato, luz e proporção primeiro.** Congele o `.h`, faça a luz final e compare a silhueta de corpo inteiro com a ficha antes de detalhar.
   Isso foi feito tarde: as cabeças estavam 7 a 20% pequenas, e pescoço, gola e tranças precisaram de nova rodada.
2. **Três frentes em paralelo:** rosto, corpo e cabelo. O cabelo nasce da superfície `cabecaSdf`, e cílios, sobrancelhas, barba e óculos seguem
   `cabecaDeforma`; assim o rosto muda sem quebrar o resto. Publique uma primeira `cabecaSdf` logo, porque o cabelo depende dela.
3. **Compare em folha,** ao lado da ficha: 0, 45, 90, 135 e 180 graus, mais todas as expressões. Foram três rodadas de rosto e de cabelo.
4. **Junte cedo.** Pescoço com gola, trança com ombro e queixo com gola só falham com tudo montado.

## O que fez diferença

- **Luz acima de tudo.** Com luz fraca e chapada a pele parecia massa. Chave quente grande de um lado, preenchimento fraco, dois contornos fortes
  por trás e fundo quase preto deram volume à pele e brilho ao cabelo sem mexer nos modelos (`src/film/estudio.h`).
- **Proporção:** cabeça maior e pescoço curto. Escale pelo topo do crânio e deixe a base do pescoço presa ao corpo.
- **Olhos:** pálpebra cobrindo o topo da íris, íris e pupila maiores nos jovens e um ponto de luz nos dois olhos. Sem isso, o olhar fica arregalado ou morto.
- **Boca aberta** é o ponto mais fraco: cantos que afinam, interior vermelho-escuro (não preto), dentes em arco com separação, língua visível.
- **Pele:** o mesmo tom no rosto e no corpo, sardas e rubor por pessoa, transição suave sob as maçãs. Sombra dura ali envelhece.
- **Cabelo:** mechas largas em S, sobrepostas em camadas, que se juntam só na ponta. Normal suave por mecha dá brilho contínuo; contraste fio a fio
  dá tufos. Linha do cabelo e nuca pedem fios curtos e finos; a risca é uma linha fina e irregular.
- **Roupa:** calça cai na vertical e dobra no tornozelo; gola dobra e assenta no ombro. Trama e tricô somem com a distância (`h.pix`), ou cintilam.

## Armadilhas

| Sintoma | Causa | Regra |
|---|---|---|
| Corpo inteiro fora de foco | A segunda câmera herdou `focus` e `fstop` do close | O motor zera a câmera em `beginFrame()`; defina-a depois |
| Parte do rosto de uma pessoa na outra | Duas cenas no mesmo `Engine` com a mesma versão de malha | O motor agora numera as malhas sem repetir; não force `version` baixo |
| Estampas trocadas | Texturas são guardadas por posição na lista | Registre as mesmas texturas, na mesma ordem, em toda cena |
| Pele granulada | `sss` gastava os números bem distribuídos que a luz usa | Corrigido no motor (erro 30 a 40% menor a 48 amostras); à distância, apague o `sss` |
| Brilho do olho no lugar errado | Ele é pintado a partir de `sunDir` | Moveu a luz principal, mova `sunDir` |
| Queixo entra na gola | Cabeça grande com aceno fundo | Inclinação pequena em crianças |
| Storyboard bom, vídeo ruim | O storyboard renderizou cada vista sozinha | Tire um quadro pelo mesmo caminho do vídeo antes do final |

## Custo medido (M3 Pro)

| Quadro | Amostras | Segundos |
|---|---|---|
| Rosto, 480×480 | 48 | 0,8 (menina) |
| Corpo inteiro, 374×480 | 48 | 0,3 (menina) |
| Rosto, 640×640 | 64 | 1,6 a 2,7 (idosos no topo) |

Preparar cada pessoa leva de 1 a 2,5 s. Em estúdio, gente é barata; o caro é o interior com muitas luzes e rebatimentos.

## Ainda não provado

Pessoa andando, falando ou segurando objetos; cabelo e tecido reagindo ao movimento; duas pessoas no mesmo quadro; cintilação num vídeo completo.
