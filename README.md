# TalkingAvatar AI

Geração local de vídeos de personagens falantes no macOS com Apple Silicon.

A pipeline principal usa:

- **Kokoro TTS** com a voz feminina `pf_dora` (português brasileiro)
- **Qwen3-TTS** do projeto [huggingface/speech-to-speech](https://github.com/huggingface/speech-to-speech), como voz alternativa
- **SadTalker** para lábios, olhos, cabeça e expressão a partir do áudio
- **LivePortrait** como alternativa de transferência de movimento facial
- **FFmpeg/FFprobe** para composição 9:16 e validação
- **MPS** quando o PyTorch encontra o Metal, com fallback para CPU

Não há API paga e a execução é por linha de comando.

## Ambiente local verificado

Máquina usada neste repositório:

- macOS 26.6.2 em Apple Silicon (`arm64`)
- 24 GB de RAM
- Python 3.11.16
- FFmpeg e FFprobe 9.1
- espeak-ng 1.52.0 (G2P do Kokoro em pt-BR)
- uv
- PyTorch 2.8.0 com MPS no ambiente do SadTalker

Ambientes isolados usados neste Mac:

| Ambiente | Função |
|---|---|
| `.venv` | SadTalker, composição e validação |
| `.venv-tts` | Kokoro TTS |
| `.venv-s2s` | speech-to-speech 1.1.0, mlx-audio 0.4.7 e Qwen3-TTS |

Pesos usados neste Mac:

- SadTalker 256 e 512
- mappings `00109` e `00229`
- BFM Fitting
- GFPGAN e pesos auxiliares
- Kokoro-82M no cache do Hugging Face
- `mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-6bit`
- `mlx-community/parakeet-tdt-0.6b-v3`, usado para conferir a narração

O instalador clona o LivePortrait em `vendor/LivePortrait`. Os pesos e o ambiente `.venv-liveportrait` ainda não foram instalados neste Mac.

## Instalação

```bash
git clone https://github.com/tadrianonet/model-local.git
cd model-local
bash scripts/install.sh
```

O instalador:

1. Confere `ffmpeg`, `ffprobe`, `uv`, `espeak-ng` e `git`
2. Clona SadTalker e LivePortrait em `vendor/`, se ainda não existirem
3. Cria `.venv` com o setup oficial do SadTalker para Python 3.11
4. Baixa os pesos do SadTalker e do GFPGAN
5. Cria `.venv-tts` e instala o Kokoro
6. Confere MPS

Para conferir o estado depois:

```bash
.venv/bin/python scripts/check_env.py
```

Voz alternativa com o motor do speech-to-speech:

```bash
uv venv --python 3.11 .venv-s2s
uv pip install -p .venv-s2s/bin/python "speech-to-speech" soundfile numpy
```

LivePortrait é opcional e exige um vídeo de direção. Depois do clone, baixe os pesos e crie o ambiente:

```bash
bash scripts/install_liveportrait.sh
```

## Gerar um vídeo com Kokoro

A imagem precisa ser original ou autorizada, com o rosto visível e de frente.

```bash
bash scripts/run.sh \
  --image assets/characters/rapunzel.jpg \
  --script assets/scripts/rapunzel_gigi.txt \
  --output output/rapunzel_gigi.mp4 \
  --size 256
```

Teste curto, útil para checar qualidade e compatibilidade:

```bash
bash scripts/run.sh \
  --image assets/characters/rapunzel.jpg \
  --script assets/scripts/rapunzel_gigi.txt \
  --output output/rapunzel_gigi_teste_5s.mp4 \
  --size 256 \
  --test-seconds 5
```

O roteiro completo da Rapunzel para a Gigi:

```bash
bash scripts/run.sh \
  --image assets/characters/rapunzel.jpg \
  --script assets/scripts/rapunzel_gigi.txt \
  --output output/rapunzel_gigi.mp4 \
  --size 256 \
  --target-seconds 30
```

Se a narração passar de 30 segundos, o Kokoro aumenta o ritmo até no máximo `1.18`, sem cortar palavras. O padrão atual começa em velocidade `0.80`.

## Gerar a voz da Rapunzel com Qwen3-TTS

O `speech-to-speech` é um agente de conversa. Neste Mac, a fala sai pelo Qwen3-TTS via MLX. Para a narração da Rapunzel foi usado o modelo VoiceDesign, com uma voz feminina original em português.

```bash
.venv-s2s/bin/python scripts/tts_qwen3.py \
  --text-file assets/scripts/rapunzel_gigi.txt \
  --output output/rapunzel_gigi_qwen3.wav
```

Para conferir se o texto foi falado por inteiro:

```bash
.venv-s2s/bin/python -m mlx_audio.stt.generate \
  --model mlx-community/parakeet-tdt-0.6b-v3 \
  --audio output/rapunzel_gigi_qwen3.wav \
  --output-path work/qwen3/rapunzel_gigi_stt \
  --format txt
```

Depois, anime o rosto com o áudio já gerado. O SadTalker precisa rodar a partir de `vendor/SadTalker`, ou receber `--checkpoint_dir` absoluto:

```bash
cd vendor/SadTalker
../../.venv/bin/python inference.py \
  --driven_audio ../../output/rapunzel_gigi_qwen3.wav \
  --source_image ../../assets/characters/rapunzel.jpg \
  --result_dir ../../work/rapunzel_gigi_qwen3/sadtalker \
  --result_name raw.mp4 \
  --checkpoint_dir ../../vendor/SadTalker/checkpoints \
  --preprocess full \
  --still \
  --size 256 \
  --expression_scale 0.85 \
  --batch_size 2 \
  --pose_style 0
cd ../..

.venv/bin/python scripts/compose_vertical.py \
  --video work/rapunzel_gigi_qwen3/sadtalker/raw.mp4 \
  --audio output/rapunzel_gigi_qwen3.wav \
  --output output/rapunzel_gigi_qwen3.mp4 \
  --sparkle-seconds 3.5

.venv/bin/python scripts/validate_video.py output/rapunzel_gigi_qwen3.mp4 \
  --min-seconds 20 --max-seconds 35 \
  --report output/rapunzel_gigi_qwen3.json
```

O atalho `scripts/run.sh` continua usando Kokoro. A voz Qwen3 entra pelo fluxo acima.

## Arquivos já gerados

| Arquivo | Conteúdo |
|---|---|
| `assets/characters/rapunzel.jpg` | Rapunzel original do conto, cabelo dourado, vestido lilás e castelo |
| `assets/scripts/rapunzel_gigi.txt` | Mensagem da Rapunzel para a Gigi |
| `output/rapunzel_gigi_teste_5s.mp4` | Teste de 5,0 s com Kokoro |
| `output/rapunzel_gigi.mp4` | Vídeo completo com Kokoro `pf_dora`, 27,4 s |
| `output/rapunzel_gigi_qwen3.wav` | Narração completa com Qwen3-TTS, 26,96 s |
| `output/rapunzel_gigi_qwen3.mp4` | Vídeo completo com a voz Qwen3, 26,96 s |

Os relatórios do FFprobe ficam ao lado de cada MP4, por exemplo `output/rapunzel_gigi.json`. Os vídeos de demonstração entram no repositório; ambientes virtuais, `vendor/` e pesos grandes ficam de fora e voltam com `bash scripts/install.sh`.

## Reutilizar com outro personagem

1. Coloque a imagem em `assets/characters/`.
2. Escreva o roteiro em `assets/scripts/`.
3. Rode o teste de 5 segundos.
4. Se o rosto, a boca e o fundo estiverem estáveis, renderize o vídeo completo.

```bash
bash scripts/run.sh \
  --image assets/characters/SEU_PERSONAGEM.jpg \
  --script assets/scripts/SEU_ROTEIRO.txt \
  --output output/SEU_VIDEO.mp4 \
  --size 256 \
  --expression-scale 0.85
```

Para a voz Qwen3 em outro roteiro:

```bash
.venv-s2s/bin/python scripts/tts_qwen3.py \
  --text-file assets/scripts/SEU_ROTEIRO.txt \
  --output output/SEU_AUDIO.wav
```

Parâmetros úteis:

- `--size 256` é o padrão mais estável em 24 GB de RAM
- `--size 512` aumenta o detalhe do rosto e o tempo de render
- `--expression-scale 0.85` deixa a expressão mais delicada
- `--test-seconds 5` gera só o começo da fala
- `--sparkle-seconds 3.5` coloca brilhos no encerramento
- `--cpu` não existe neste atalho: o SadTalker usa MPS e cai para CPU se o Metal não estiver disponível

Para forçar CPU no SadTalker:

```bash
.venv/bin/python vendor/SadTalker/inference.py --cpu ...
```

## Saída

O MP4 final fica em `output/`, com:

- 1080 × 1920
- H.264 + AAC
- áudio da narração
- sem legendas e sem música
- brilhos suaves no encerramento do vídeo completo

## Limites

- SadTalker anima o rosto. Ele não inventa caminhada, gestos de braço ou mudança de cenário.
- O fundo da imagem de referência é preservado pelo modo `--preprocess full --still`.
- A voz Kokoro `pf_dora` e a voz Qwen3 VoiceDesign são sintéticas. Elas não imitam uma dubladora real.
- Use somente imagens originais ou com autorização.
- LivePortrait transfere movimento de um vídeo de direção. Para fala a partir de texto, o caminho principal continua sendo TTS + SadTalker.
- O Qwen3-TTS recomenda o idioma nativo de cada locutor. A narração da Rapunzel usou VoiceDesign em português, com qualidade conferida por transcrição local.

## Estrutura

```
assets/characters/     imagens de referência
assets/scripts/        roteiros em texto
scripts/install.sh     instalação do SadTalker e do Kokoro
scripts/run.sh         geração com Kokoro + SadTalker
scripts/tts_kokoro.py  narração Kokoro
scripts/tts_qwen3.py   narração Qwen3-TTS
scripts/check_env.py   diagnóstico
.venv/                 ambiente local do SadTalker
.venv-tts/             ambiente local do Kokoro
.venv-s2s/             ambiente local do speech-to-speech / Qwen3-TTS
output/                vídeos, áudios e relatórios finais
vendor/SadTalker       clonado na instalação
vendor/LivePortrait    clonado na instalação
```
