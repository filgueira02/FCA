---
name: editar-video
description: Edita vídeos falados verticais (Reels/TikTok/Shorts) no estilo EDIT.IA PRO — corte de pausas, legenda palavra por palavra, gancho, palavra de impacto, painel/checklist, zoom, tratamento de áudio, trilha com ducking e efeitos sonoros. Use quando o usuário pedir para editar um vídeo, colocar legenda, cortar pausas ou tratar o áudio de uma gravação.
---

# Editar vídeo (estilo EDIT.IA PRO)

Pipeline usado no vídeo do Dr. sobre RMI/aposentadoria (36,8 s → 34,3 s, 1080×1920).
Scripts em `scripts/`. Exemplos visuais dos estilos: https://editiapro.com (seção de estilos).

## Ferramentas
- **ffmpeg / ffprobe**: cortes (trim+concat), escala lanczos, cor (eq/colorbalance), unsharp, filtros de áudio, loudnorm, mux.
- **faster-whisper** (`pip install faster-whisper`), modelo **large-v3**, int8 CPU. O `small` erra muito em PT jurídico.
  - Rede: liberar `huggingface.co`, `cdn-lfs.hf.co`, `cas-bridge.xethub.hf.co`, `cas-server.xethub.hf.co`, `us.aws.cdn.hf.co`; rodar com `HF_HUB_DISABLE_XET=1`.
  - Passe o áudio como array numpy (o `av` instalado não aceita `metadata_errors`).
  - Use `initial_prompt` com o vocabulário do tema (ex.: "RMI, renda mensal inicial, aposentadoria, INSS, reforma da Previdência, histórico contributivo, Plano Real").
- **Pillow + numpy**: renderização quadro a quadro (ffmpeg rawvideo → Python → ffmpeg libx264), gráficos, legendas e síntese de trilha/SFX.
- **Fonte**: Inter (Black/ExtraBold/Bold/SemiBold) em `/usr/share/fonts/opentype/inter/`.

## Passo a passo
1. `ffprobe` no vídeo; contact sheet: `ffmpeg -i in.mp4 -vf "fps=1/4,scale=232:-1,tile=5x2" -frames:v 1 sheet.png`; `volumedetect` para ver o nível da voz.
2. `ffmpeg -i in.mp4 -ac 1 -ar 16000 a16.wav` → `HF_HUB_DISABLE_XET=1 python3 -I scripts/transcrever.py a16.wav words.json large-v3 "<vocabulário>"`.
3. `python3 -I scripts/cortar.py WORKDIR`: corta só as pausas entre palavras.
   - **Nunca corte por limiar de energia puro.** Isso comeu palavras ditas baixo ("aposentadoria", "não é bem assim").
4. **Verificação obrigatória**: transcreva `cut.mov` de novo (→ `cutwords.json`) e compare com o original. Nenhuma palavra pode sumir.
5. Revise o texto das legendas: corrija erros do Whisper e anote ao usuário os trechos duvidosos e as imprecisões técnicas.
6. Copie `scripts/render_template.py`, reescreva `overlays()`/`ZOOMS`/`split_amount()` para o roteiro e gere previews: `WORKDIR=... python3 -I render.py 1.0 5.0 ...`. Monte as previews numa folha e confira (sobreposição com o rosto, legibilidade). Depois rode o render completo.
7. Ajuste os tempos de SFX em `mixar_audio.py`, rode e confira os LUFS: `ffmpeg -i mix.wav -af ebur128 -f null -`.
8. Mux: `ffmpeg -i video_noaudio.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart saida.mp4`. Confira com uma folha a cada 3 s.

## Estilos (catálogo do editiapro.com; exemplos visuais em https://editiapro.com)
1. **Corte de pausas e erros** / **melhor tomada** (se gravou 2×, fica a melhor).
2. **Legenda palavra por palavra**: grupos de até 3 palavras/17 caracteres, quebra na pontuação.
   - Palavra ativa em dourado com "pulo" de 10%; as futuras ficam a 45%.
   - Inter Black 70 px, contorno preto de 7 px e sombra. Fica em y≈1390, ou y≈1510 no layout dividido.
3. **Gancho na tela**: a primeira frase em letra grande no topo, palavra-chave colorida, entrada com pop (easeOutBack).
4. **Palavra de impacto**: termo gigante (300 px), com faixa colorida explicativa embaixo. Vem com punch-in de zoom e whoosh.
5. **Checklist / motion no tempo da fala**: os itens entram quando a palavra é dita; o anterior ganha ✓.
   - Layout dividido: o vídeo desce 380 px e o topo fica com o fundo desfocado + azul-marinho 84%.
6. **Painel/tiles de fórmula** (×, ÷, =) e **carimbo** vermelho inclinado com tremida ("NÃO É BEM ASSIM!").
7. **Recorte sem pano verde** (precisa de modelo de segmentação; não usado).
8. **Trilha e efeitos**: a trilha abaixa quando a pessoa fala (sidechaincompress); SFX junto com as animações (whoosh, pop, ding, thud).
- **Zoom**: alterna 1.0/1.04–1.24 nos momentos-chave, com push-in lento de +1,2%/s.
- **CTA final**: pílula dourada "Siga para mais dicas…".
- **Paleta usada (advocacia)**: dourado #F5B731, azul-marinho #0A1B34, branco, vermelho #E53946.

## Cadeia de áudio da voz
`highpass=f=85, afftdn=nf=-28, equalizer 220Hz -2.5dB, equalizer 3.8kHz +3dB, high-shelf 9kHz +1.5dB, acompressor thr -22dB 3.5:1 makeup 4, alimiter` → mix com trilha (vol 0.55, ducking) + SFX → `loudnorm I=-14 TP=-1.5 LRA=9`.

## Cuidados
- Não inventar fala. O que não foi dito (ex.: "EC 103/2019") só entra em gráfico e deve ser avisado ao usuário para conferir.
- Em temas jurídicos, apontar imprecisões. Exemplo: o período básico de cálculo começa em **julho/1994** (Lei 9.876/99); o Dr. falou "março".
- Arquivos de entrega ficam em `/home/user`; os temporários vão no scratchpad.
