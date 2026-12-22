"""Teste opcional de cinco cenários usando a biblioteca ativa."""
import argparse
from pathlib import Path
import os
import re
import yaml
from imagens import preparar
from biblioteca import ler, salvar

os.chdir(Path(__file__).resolve().parent)
parser = argparse.ArgumentParser()
parser.add_argument('personagem',nargs='?',default='CLARA')
nome = parser.parse_args().personagem
if not re.fullmatch(r'[\w-]+',nome):
    parser.error('Use o ID da biblioteca, por exemplo CLARA')
out = Path('testes')/('biblioteca_'+nome)
out.mkdir(parents=True,exist_ok=True)
arq = out/'roteiro.json'
if not arq.exists():
    salvar(arq,[dict(personagens=[nome],cenario=local,camera='medium shot')
                for local in ler(Path('cenas_teste.json'))])
config = yaml.safe_load(Path('config.yaml').read_text('utf-8-sig'))
preparar(out,config['comfy'],so_imagens=True)
print(out/'imagens')

