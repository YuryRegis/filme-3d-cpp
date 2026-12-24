# Prancha de referência e geração por terceiros

Leia quando faltar prancha do personagem ou objeto principal, ou antes de usar qualquer serviço externo que gere conteúdo.

## Portão de custo

**Nenhuma imagem é gerada por serviço de terceiros sem o OK do autor no chat.** Vale para Nano Banana/Gemini, GPT/Codex, ElevenLabs, DaVinci, Midjourney,
Figma Weave e qualquer outro, por MCP, CLI, API ou navegador, **inclusive quando outra skill é quem chama o serviço** (a `model-sheet`, por
exemplo). Vale também para áudio e vídeo gerados fora. O motivo: a geração gasta dinheiro ou cota do autor, não tem estorno e manda as
referências dele para fora da máquina.

`--auto` **não** dispensa este portão: a flag autoriza render local, não gasto.

Antes de perguntar, levante o custo, sem gerar nada:

1. Procure a estimativa do próprio serviço (parâmetro de estimativa, saldo ou uso da conta, tabela de créditos da ferramenta).
2. Se não houver, consulte a página oficial de preços e diga a data da consulta.
3. Se ainda assim não souber, diga "não consegui estimar" e em que unidade ele cobra (crédito, cota do plano, dinheiro). **Nunca invente valor nem
   cite preço de memória.**

Pergunte numa mensagem só e termine o turno:

> **Gerar a prancha do personagem?**
> - **Serviço:** nome e conta usada (plano do ChatGPT, créditos do ElevenLabs...)
> - **Quantidade:** 1 imagem, mais no máximo 1 correção
> - **Custo previsto:** X por imagem, até Y no total, e a fonte; ou "não consegui estimar: consome a cota do plano"
> - **O que sai da máquina:** o texto do prompt e estas referências: ...
> - **Alternativa sem custo:** seguir sem prancha

O OK cobre só o serviço, a quantidade e o teto informados. Outra imagem, outro serviço ou custo maior: pergunte de novo. Se o autor já autorizou no pedido,
dizendo serviço e quantidade ou limite, isso é o OK; mostre a estimativa e siga. Silêncio ou "legal" sobre outra coisa não é.

Falha sem imagem entregue pode ser tentada mais uma vez só se o serviço não cobrou. Na dúvida, pergunte. Depois de gerar, anote no `ROTEIRO.md` (ou na resposta,
no `--anime`) serviço, quantidade e custo real ou estimado, e informe ao autor.

## De onde vem a prancha

Prancha é a folha com o mesmo personagem em vários ângulos. **Se o autor enviou uma, use-a e não ofereça gerar outra.** Só proponha nova se ela não atender ao
que o modo exige, dizendo o que falta. Foto ou imagem de um ângulo só não é prancha, mas serve de referência para criar uma.

Precisa de prancha: personagem ou objeto principal de filme com forma própria, avatar novo do `--apresentador` e todo `--anime`. Não precisa: cenário, formas simples,
os modelos que a skill já traz e o que já existe modelado no projeto.

Sem prancha, siga esta ordem:

**1. A skill `model-sheet` está na lista de skills da sessão** (ou uma variante, como `model-sheet-v2`): é a primeira escolha.
Apresente-a em primeiro lugar e como a opção recomendada, também em filme curto: é o caminho que dá o mesmo personagem em todos os ângulos. Não recomende seguir sem
prancha para poupar o autor do custo; mostre o custo e deixe-o decidir. Leia o `SKILL.md` dela para saber o que ela usa para gerar.
- Usa serviço externo: passe pelo portão de custo **antes de invocá-la**, porque ela pode gerar assim que é chamada. Ofereça também as outras opções abaixo em uma linha.
- Gera localmente: não há custo de terceiros; avise e siga.
- Com o OK, invoque com `OBJETO`, `ESTILO` (o do filme) e as referências do autor. Para `--anime`, inclua os requisitos de layout abaixo. Copie o resultado para `PASTA/referencias/`.

**2. Não há `model-sheet`:** ofereça as opções numa pergunta só, sem escolher por ele:

| Opção | O que acontece |
|---|---|
| **A. Enviar uma prancha** | O autor passa o arquivo que tem |
| **B. Receber um prompt** | Você escreve o prompt pronto (molde abaixo), ele gera no serviço que preferir e devolve a imagem. Você não gasta nada por ele |
| **C. Conectar um serviço por MCP** | Nano Banana, Codex ou outro que ele já assine. Se já houver um conectado, diga qual. Depois de conectar, passe pelo portão de custo |
| **D. Seguir sem prancha** | Você cria o visual em código e ele aprova no storyboard. Não vale para `--anime` |

Na opção C, instalar ou conectar também depende do OK. Consulte a documentação oficial do servidor MCP, diga o que será instalado e de quem é, e deixe login e chaves com o
autor: nunca peça chave no chat nem a grave em arquivo do projeto. Ferramenta recém-conectada pode exigir sessão nova.

**Com `--auto`:** sem prancha e sem autorização prévia, use a opção D e avise na entrega. No `--anime` não existe opção D: pare e pergunte.

Junte essa pergunta às do roteiro, para o autor responder tudo de uma vez. Prancha gerada é proposta: abra, confira se o personagem é o mesmo em todas as vistas e mostre ao autor
antes de modelar (salvo `--auto`).

## Molde do prompt

Troque os colchetes por atributos concretos, com cor em hex, quantidade e lado de cada peça. Texto vago sai diferente em cada vista. Entregue num bloco de código, com as
imagens que o autor deve anexar.

```
Character model sheet, 16:9, highest resolution available. The SAME single character in every view: identical face, proportions, clothes, colors and accessories.
Subject: [who or what, age or type, silhouette, proportions].
Colors and materials: [part: #hex, finish; part: #hex, finish].
Clothes and accessories: [item, exact position, quantity]. Asymmetries: [none, or item and which side].
Style: [style of the film, e.g. anime, flat two-tone cel shading, clean ink lines / realistic 3D, physically based materials].
Row 1, full body, same height, aligned feet, evenly spaced, not touching: 3/4 front, front, side profile, 3/4 back, back.
Row 2: head close-ups from the front, 3/4 and profile, plus [expressions or details that matter to the story].
Neutral standing pose, arms down and slightly away from the body, orthographic look, soft even light, plain [background] background.
No text, no logos, no watermark, no extra characters, nothing cropped.
```

Marca nunca é desenhada pelo gerador: peça sem logo e aplique depois o arquivo oficial.

Para `--anime`, use só a linha 1 do molde (`Row 1`), mantenha essa ordem de vistas, com 3/4 e perfil virados para o mesmo lado, fundo liso e escuro e roupa que contraste com ele. Confira em
`references/ficha-para-3d.md` os itens sem molde antes de gastar com a imagem.
