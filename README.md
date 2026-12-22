# serie-maker

Ferramentas em Python para planejar cenas, organizar personagens e gerar episódios de microdrama em um fluxo local. Projeto desenvolvido com assistência de IA.

## O que está neste repositório

Código de composição, planos, imagens, alinhamento e testes, além de exemplos de biblioteca e cenas. Os arquivos de mídia, modelos, vozes, configurações locais e resultados renderizados não foram publicados.

## Executar os testes

Use Python 3.12 em um ambiente virtual. Depois de instalar `requirements.txt`, execute os arquivos `testar_*.py` conforme as dependências disponíveis. Alguns testes e a geração completa exigem ComfyUI e modelos externos que não acompanham esta versão pública.

## Gerar um episódio

O fluxo local usa `python gerar.py ep01` com uma pasta `episodios/ep01` que contenha roteiro e ativos compatíveis. Consulte `biblioteca.exemplo.json` e `cenas_teste.json` como referências de formato. A preparação de modelos e ativos deve ser feita separadamente.

## Estado

Esta publicação demonstra o código e a estrutura do projeto. Ela não inclui um episódio final reproduzível somente com os arquivos daqui. Os modelos, vozes e mídias utilizados exigem conferência de licença antes de redistribuição.
