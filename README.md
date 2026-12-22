# serie-maker | Windows 11

## Primeiro vídeo

Neste PC o ambiente já está pronto. Abra a pasta do projeto pelo Explorador,
digite cmd na barra de endereço e pressione Enter. Execute um comando de cada vez.

    python gerar.py ep01
    python gerar.py --todos

Abra saida\ep01.mp4. O segundo comando processa todas as pastas ep seguidas de números com roteiro.json. Se uma falhar, o programa tenta as demais e retorna erro no fim.

## Instalação em outra pasta ou computador

1. Extraia o ZIP numa pasta gravável, por exemplo C:\serie-maker. Use Windows 11 x64.
2. Se necessário, instale Python 3.12 x64 de https://www.python.org/downloads/windows/ com pip e marque Add Python to PATH. Abra um novo cmd na pasta e confira com python --version.
3. Com internet, execute instalar.cmd pelo cmd. Ele instala uv, Python 3.12 isolado, dependências de requirements.lock, FFmpeg via imageio-ffmpeg e baixa os modelos Faber pt_BR medium e Faster-Whisper base. Aguarde “Modelos prontos”. Se a conexão cair, repita. O Python principal permanece instalado como antes.
4. Rode python gerar.py ep01. O programa seleciona .venv automaticamente a partir do Python global. Se outro ambiente estiver ativo, use .venv\Scripts\python.exe gerar.py ep01. Depois da instalação a fase 1 funciona offline.
5. Para testar CPU, mixagem e uma simulação HTTP local do ComfyUI, execute .venv\Scripts\python.exe testar.py com o exemplo original.

Mantenha o projeto na mesma pasta após instalar. Para mudar de lugar, extraia o ZIP e instale novamente. Os modelos são baixados por preparar.py de rhasspy/piper-voices e Systran/faster-whisper-base no Hugging Face. Confira as licenças da voz, modelos, imagens e trilha antes de distribuir o resultado.

## Montagem por planos

Rode **python gerar.py ep02** para produzir o exemplo de 20 segundos em saida/ep02.mp4. Ele usa oito planos, dois flashes e uma música de dez segundos repetida em loop. O script sons_demo.py recria os WAV originais do exemplo e substitui os arquivos correspondentes.

### Criar um episódio

1. Crie episodios/ep03/imagens e episodios/ep03/sfx.
2. Coloque as fotos PNG, JPG, JPEG ou WebP em imagens e os sons em sfx. Prefira imagens verticais 9:16. O recorte é central.
3. Salve o texto abaixo como episodios/ep03/roteiro.json em UTF-8. Use as imagens e os sons do ep02 para experimentar.
4. No cmd na pasta do projeto, rode python gerar.py ep03. Confira o resultado em saida/ep03.mp4.

```json
[
  {
    "narracao": "À meia-noite, o telefone tocou.",
    "duracao": 6,
    "imagens": [
      {"arquivo": "001.png", "movimento": "zoom_in", "zoom": 0.20, "sfx": "toque.wav"},
      {"arquivo": "002.png", "movimento": "direita", "transicao": "flash", "sfx": "vento.wav", "volume_sfx": 0.12}
    ]
  },
  {
    "narracao": "Na mesa, encontrei uma chave.",
    "duracao": 5,
    "imagens": ["003.png", {"arquivo": "004.png", "sfx": "chave.wav"}]
  }
]
```

### Duração e imagens

- Cada item de imagens é um nome ou objeto com arquivo. Os planos dividem a cena em partes iguais, com diferença máxima de um quadro. A duração mínima é o maior valor entre a fala real, duracao em segundos e dois segundos por item. O programa completa com silêncio se precisar. A voz nunca é acelerada. duracao_aprox continua informativa.
- Cada plano dura de 2 a 4 segundos. Cenas de menos de 4 segundos com uma imagem usam um único plano. A partir de 4 segundos entram pelo menos dois. Se faltarem imagens, a sequência se repete com as configurações de cada item, inclusive efeitos. Use entradas separadas para evitar repetir um efeito.
- Sem imagens no JSON, o formato anterior continua válido. Use 001.png para a primeira cena, 002.png para a segunda etc. Nesse modo, se faltar uma foto e comfy estiver ativo, o prompt_imagem da cena gera uma imagem. Listas explícitas aceitam arquivos e prompts no mesmo episódio.
- O Piper mede a fala pelo WAV. O Faster-Whisper estima as palavras na CPU, com a grafia do roteiro e interpolação quando as contagens divergem. Revise nomes e números.

### Personalizar config.yaml

- camera.movimentos alterna zoom_in, direita, esquerda, zoom_out, cima, shake e baixo ao longo do episódio. Use movimento no plano para escolher manualmente. As direções indicam para onde a câmera olha. zoom é a fração de aproximação de 0.10 a 0.25. Nos pans e no shake ela define a margem para deslocamento. shake_px regula a amplitude. duracao_alvo aceita 2 a 4 segundos.
- transicao aceita corte (padrão) ou flash na entrada do plano, exceto na abertura. O flash dura flash_frames quadros, por padrão 3 a 30 fps. flash_opacidade vai de 0 a 1. vinheta controla o escurecimento nas bordas e grain a intensidade do ruído. Use 0 para desativá-los.
- legenda usa Arial Black, tamanho 92, contorno preto e até três palavras. A palavra ativa recebe cor e as demais ficam brancas. Aumentar margem_inferior sobe o texto. Escreva cores entre aspas.
- Um arquivo musica.wav dentro da pasta do episódio tem prioridade sobre musica no YAML. Para uma trilha global, use musica: "musicas/trilha.mp3". O ganho volume é 0.07 e a música repete até o fim. Sem arquivo local e com musica: null, só se ouvem narração e efeitos.
- sfx toca no início do plano e é cortado ao final dele. volume_sfx aceita ganho por plano ou o valor global. Use caminhos relativos à pasta sfx do episódio.
- voz aponta para um modelo Piper com o .onnx.json ao lado. whisper aponta para o modelo local multilíngue. encoder: auto testa h264_amf e recorre a libx264 se indisponível. Use cpu para forçar libx264. O FFmpeg do PATH tem prioridade sobre a cópia instalada.
- O cache reaproveita voz, tempos e vídeo por cena. Alterar sons refaz apenas a mistura. Para reconstruir, feche o programa e renomeie cache. Evite montar o mesmo episódio simultaneamente.
- Para testar a montagem do ep02, rode .venv\\Scripts\\python.exe verificar_ep02.py com o roteiro e o áudio originais.

## Gerar e revisar imagens por plano

Coloque biblioteca.json ao lado de gerar.py. Consulte [biblioteca.exemplo.json](biblioteca.exemplo.json), [roteiro de cenas](exemplos/roteiro_cenas.json), [lista de planos](exemplos/roteiro_planos.json) e [guia de personagens](PERSONAGENS.md).

1. Prepare episodios/ep04/roteiro.json e rode python gerar.py ep04 --validar. Para validar sem narração, acrescente --so-imagens.
2. Abra C:\AI_STUDIO\comfyui\abrir.cmd se precisar de imagens novas. O instalador do serie-maker não inclui o ComfyUI, seus modelos e extensões.
3. Use python gerar.py --referencias CLARA para criar seis candidatas. Copie manualmente as aprovadas para referencias/CLARA/. O primeiro ID em personagens é o principal por padrão. Apenas ele recebe IP-Adapter. Com personagens vazio, nenhum retrato é injetado.
4. Rode python gerar.py ep04 --so-imagens. As imagens existentes são mantidas. Para trocar uma delas, marque regerar como true no respectivo plano. A seed é salva e a marca volta para false automaticamente após a geração.
5. Revise as imagens e rode python gerar.py ep04 para montar o vídeo.

## Controle de aprovação e textos para postagem

Edite controle.csv e marque aprovado na coluna status após revisar cada vídeo. O comando python gerar.py --todos --pular-aprovados ignora esses episódios. Sem o filtro, todos entram no processamento. A data de postagem é manual.

Edite post.json em cada pasta do episódio e rode python gerar.py --todos --posts para atualizar os arquivos post.txt. Acrescente --pular-aprovados para preservar os aprovados. Nada é publicado. Consulte [PROJECT_NOTES.md](PROJECT_NOTES.md) para o exemplo de JSON, a configuração e os passos para retomar.


