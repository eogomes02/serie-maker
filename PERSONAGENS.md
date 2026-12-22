# Biblioteca e referências

## Preparar os arquivos

Coloque biblioteca.json na raiz do serie-maker, junto de gerar.py. O projeto inclui [biblioteca.exemplo.json](biblioteca.exemplo.json) com CLARA e MIGUEL fictícios. É um modelo de estrutura. Para experimentar sem a biblioteca definitiva, copie o exemplo com o nome biblioteca.json apenas se esse arquivo ainda não existir. Os JSONs usam UTF-8.

- style_base, negative_base, negative_cenario_vazio e negative_retrato são textos na raiz.
- personagens mapeia IDs para texto ou objetos com o campo prompt. Cada ID deve ser igual ao nome da pasta do personagem. Use letras, números, hífen ou sublinhado.
- expressoes, cenarios, objetos, acoes, cameras e luzes são catálogos opcionais com o mesmo formato. Os campos do plano usam o singular, sem acentos. Um ID em maiúsculas ou com prefixo @ precisa existir. Para texto livre use uma frase em minúsculas ou com espaços.
- O texto positivo segue a ordem estilo, personagens na sequência indicada, expressão, cenário, objeto, ação, câmera e luz. O enquadramento vem de camera. Evite fixar distância, ângulo ou cenário em style_base e nas descrições pessoais.
- O negativo sempre inclui negative_base. Quando personagens é [], acrescenta negative_cenario_vazio e remove os nós de referência e IP-Adapter. Com uma pessoa, acrescenta negative_retrato. Com duas ou mais, usa só a base.

## Gerar e aprovar referências

1. Inicie o ComfyUI local com C:\AI_STUDIO\comfyui\abrir.cmd e aguarde a porta 8188.
2. Na pasta serie-maker, rode **python gerar.py --referencias CLARA**. Troque CLARA pelo ID desejado. Cada execução cria uma pasta nova em candidatas/CLARA/ com data e hora. São seis pedidos separados de retratos, de frente, a 45 graus, de perfil, com alegria, medo e tristeza. O manifesto.json registra prompts e seeds. A geração inicial usa só a descrição, portanto a identidade pode variar.
3. Confira as imagens. Crie referencias/CLARA/ e copie para lá apenas as aprovadas. Nomeie o melhor retrato principal.png. Use uma foto nítida com rosto centralizado. O fluxo recorta um quadrado central antes de aplicar IP-Adapter Plus Face.
4. A prioridade é o arquivo com nome principal, depois o primeiro em ordem alfabética. PNG, JPG, JPEG e WebP são aceitos. Só uma referência entra por plano. O cliente envia uma cópia com nome baseado no conteúdo para a pasta input do ComfyUI em 127.0.0.1. Nenhuma candidata entra automaticamente em referencias.
5. Sem aprovação, o programa avisa e usa apenas o texto. Com duas ou mais pessoas, principal escolhe a única identidade visual guiada. Sem esse campo, vale o primeiro ID da lista. Os outros personagens dependem do texto e podem trocar traços ou roupa. Não há substituição automática pela referência de outra pessoa.

## Formatos de roteiro

Veja [lista de planos](exemplos/roteiro_planos.json) e [cenas com planos](exemplos/roteiro_cenas.json). No primeiro formato cada item tem narração própria e usa 001.png, 002.png etc. No segundo, os planos dividem a narração da cena e usam 001_001.png, 001_002.png etc. Também se aceitam os objetos externos com cenas ou planos. A chave imagens continua válida no lugar de planos.

```json
[
  {
    "narracao": "O relógio parou. Clara viu Miguel no fim da plataforma.",
    "duracao": 7,
    "planos": [
      {"personagens": [], "cenario": "ESTACAO", "objeto": "RELOGIO", "camera": "ABERTO"},
      {"personagens": ["CLARA"], "expressao": "MEDO", "acao": "ESPERA", "camera": "MEDIO"},
      {"personagens": ["CLARA", "MIGUEL"], "principal": "CLARA", "cenario": "ESTACAO", "camera": "wide two shot", "luz": "NOITE"}
    ]
  }
]
```

Para cada plano compacto, informe personagens e ao menos um campo visual adicional. Os campos de montagem continuam disponíveis, inclusive arquivo, movimento, sfx e transicao. Evite editar o roteiro durante uma geração. Os roteiros antigos com imagens prontas continuam válidos. prompt_imagem antigo sem personagens não herda uma ficha. Sem biblioteca, esse formato usa só o texto do próprio prompt.

## Validar, gerar e revisar

- python gerar.py ep04 --validar confere o episódio antes da geração. Use também --so-imagens para dispensar a narração. O validador funciona sem servidor. A disponibilidade do checkpoint, do sampler e dos nós depende do ComfyUI ao executar.
- python gerar.py ep04 --so-imagens gera arquivos faltantes. A seed inteira de cada plano é gravada no roteiro após sucesso. Uma seed explícita é respeitada se faltar a imagem. Arquivos existentes sem seed histórica continuam intactos.
- Para substituir uma imagem, marque apenas esse plano com "regerar": true. Após salvar a nova imagem, o programa registra a nova seed e muda regerar para false. Se o servidor falhar, a solicitação continua pendente. Após mudar uma aprovação, use essa marca nos planos afetados.
- python gerar.py ep04 usa os arquivos revisados para o MP4. A configuração em comfy permite alterar width, height, sampler, steps, cfg e peso_ipadapter. Os padrões são 768 por 1344, euler, 22, 6 e 0.69. O vídeo final continua em 1080 por 1920.
- .venv\Scripts\python.exe testar_personagem.py CLARA usa a GPU para comparar cinco cenários em testes/biblioteca_CLARA/imagens. Renomeie a pasta de teste se quiser uma rodada nova.
- .venv\Scripts\python.exe testar_biblioteca.py usa servidor simulado em diretório temporário, sem GPU e sem alterar o controle real.

## Componentes instalados

O arquivo personagem_api.json é um modelo de grafo preenchido por comfy.py. O diretório C:\AI_STUDIO\comfyui\ComfyUI_windows_portable\ComfyUI contém a extensão custom_nodes/ComfyUI_IPAdapter_plus (revisão a0f451a5113cf9becb0847b92884cb10cbdec0ef), models/ipadapter/ip-adapter-plus-face_sdxl_vit-h.safetensors, models/clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors e models/checkpoints/sd_xl_base_1.0.safetensors.

