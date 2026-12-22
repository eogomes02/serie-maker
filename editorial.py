"""Controle local de episódios e preparação de textos, sem publicação."""
import csv
import json
import re
from pathlib import Path


def sincronizar(pastas, arquivo=Path('controle.csv')):
    status = {}
    linhas = [['episódio','status','data de postagem']]
    sep = ';'
    if arquivo.exists():
        with arquivo.open(encoding='utf-8-sig',newline='') as f:
            sep = ';' if ';' in f.readline() else ','
            f.seek(0)
            linhas = [row for row in csv.reader(f,delimiter=sep) if any(row)]
        if not linhas:
            raise ValueError('controle.csv vazio. Confira o arquivo.')
        cab = [s.strip().casefold().replace('ó','o').replace('_',' ') for s in linhas[0]]
        if cab not in (['episodio','status','data de postagem'],['episodio','status','data postagem']):
            raise ValueError('Confira o cabeçalho de controle.csv: episódio, status, data de postagem')
        for n,row in enumerate(linhas[1:],2):
            ep = row[0].strip().lower()
            if len(row)!=3 or not re.fullmatch('ep[0-9]+',ep) or ep in status:
                raise ValueError(f'Linha inválida ou repetida em controle.csv, linha {n}')
            status[ep] = row[1].strip().casefold()
    novos = sorted({p.name for p in pastas if (p/'roteiro.json').is_file()}-status.keys())
    if novos:
        for ep in novos:
            linhas.append([ep,'pendente',''])
            status[ep] = 'pendente'
        tmp = arquivo.with_suffix('.csv.tmp')
        with tmp.open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f,delimiter=sep).writerows(linhas)
        tmp.replace(arquivo)
    return status


def gerar_post(pasta):
    dados = json.loads((pasta/'post.json').read_text(encoding='utf-8-sig'))
    titulo = dados.get('titulo',dados.get('título'))
    legenda = dados.get('legenda')
    tags = dados.get('hashtags')
    if isinstance(tags,str):
        tags = tags.replace(',',' ').split()
    if not all(isinstance(t,str) and t.strip() for t in (titulo,legenda)):
        raise ValueError('Preencha titulo e legenda no post.json')
    if not isinstance(tags,list) or not tags or not all(
            isinstance(t,str) and re.fullmatch(r'#?\w+',t.strip()) for t in tags):
        raise ValueError('Use hashtags sem espaços, com ou sem #, no post.json')
    hashtags = ' '.join(dict.fromkeys('#'+t.strip().lstrip('#') for t in tags))
    texto = '\n\n'.join([titulo.strip(),legenda.strip(),hashtags])+'\n'
    arquivo = pasta/'post.txt'
    tmp = arquivo.with_suffix('.txt.tmp')
    tmp.write_text(texto,encoding='utf-8')
    tmp.replace(arquivo)
    return arquivo

