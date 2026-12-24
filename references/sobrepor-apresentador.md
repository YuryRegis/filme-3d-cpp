# Apresentador por cima de outro vídeo

Para quando o alvo **já contém a mesma fala** do apresentador. Validado numa apresentação de 26 min (47.255 quadros), sem falha em três revisões.
O script é `scripts/sobrepor.py`; `python3 sobrepor.py` sem argumentos mostra o uso.

## O que pedir

- Vídeo alvo (30 quadros por segundo) e o áudio da fala.
- Onde ele fica: uma imagem com o lugar marcado basta. Meça a marca na escala do alvo; a captura de tela costuma ter outra escala.
- Em que cenas ele **não** pode aparecer: exemplos em imagem.

## Fluxo

```
S=<skill>/scripts/sobrepor.py
# PASTA/montagem.json: alvo, quadros (render/final_* do projeto), fala, caixa [x, y, lado], eventos [[ini_s, fim_s, "motivo"]]
python S sincronia PASTA        # Python com numpy
python3 S linha PASTA           # Python com PIL daqui em diante; confira a lista impressa
python3 S montar PASTA 35 115   # prévia com som -> mostre e espere o OK
python3 S montar PASTA          # vídeo inteiro, WebM
python3 S leve PASTA            # MP4 para chat, se pedirem
```

Faça a prévia com os primeiros quadros prontos, **enquanto o render longo ainda roda**: posição, fades e boca são aprovados horas antes.
Não apague os PNG do render: a montagem parte deles, sem recomprimir o avatar.

## Sincronia

- O instante "perto de 0:36" dito pelo autor é só o ponto de partida. A forma de onda, comparada em vários pontos, deu 35,400 s exatos.
- Um ponto só não basta: deriva entre o começo e o fim revela corte ou mudança de ritmo. O script recusa nesse caso.
- O som do resultado é **sempre o do alvo**. O MP3 tem 25 ms de atraso próprio no início; reaproveitá-lo tira a boca do lugar.

## Quando ele some

- O fade (0,5 s) fica inteiro fora do evento, com 4 quadros livres de cada lado.
- Se sobrar menos de 1,5 s inteiro entre dois eventos, ele continua escondido. Aparecer e sumir logo parece defeito.
- `entrada_extra` atrasa a entrada, para não coincidir com o fade do próprio alvo.
- **Ache os eventos nos pixels do alvo**, no vídeo inteiro: cor da transição num mapa pequeno, cabeçalho do cartão por comparação com um modelo em
  qualquer altura. O plano de edição ajuda, mas não listava uma das transições, e a margem do mural estava 1 a 2 quadros curta.
- Combine com o autor o que conta como transição. Na validação: só a varredura colorida, não a troca de conteúdo no mesmo assunto.
- Procure texto ou botão importante atrás dele e informe os tempos. Esconder um trecho é só mais um evento: refaz a montagem, não o render.

## Imagem

- Reduza com alfa premultiplicado, senão surge halo escuro. Caixa com x, y e lado pares, senão a cor desalinha.
- Marque a cor (bt709, faixa tv) no arquivo final; sem isso alguns players mudam o tom.

## Revisão do arquivo final

Lance três agentes em paralelo, só leitura, medindo o arquivo pronto e não os scripts:

1. **Boca e som:** atraso do áudio em vários pontos; qual quadro do avatar combina com cada instante; lábios fechados em P, B e M.
2. **Visibilidade:** diferença entre final e alvo no canto, em todos os quadros; eventos achados por conta própria; fades sem salto.
3. **Imagem:** posição contra a marca, bordas em fundo claro e escuro, resto da tela igual ao alvo, arquivo inteiro sem erro.

Armadilha: buscar com `-ss` sem `-fps_mode passthrough` repete ou pula um quadro e acusa um atraso falso de ±1.

## Entrega

| Arquivo | Uso |
|---|---|
| WebM com áudio | Avatar original, preservado |
| Cópia sem áudio | `ffmpeg -i avatar.webm -map 0:v -c copy -an avatar_sem_audio.webm`; a imagem fica idêntica |
| `*_com_apresentador.webm` | Final. Não abre no QuickTime; use o navegador |
| `*_teams.mp4` | Para chat: 1080p, 170 MB contra 507 MB. A transparência já não importa, porque o fundo é o próprio vídeo |

Em 1080p com `crf 27` o texto pequeno da interface seguiu legível. Em 720p seriam uns 120 MB, com texto menos nítido.

**Custo (M3 Pro):** 26 min de vídeo levam uns 15 min para montar e 5 para a versão leve.
