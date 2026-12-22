"""Teste do CLI em pasta descartável. Não altera o controle real."""
import csv
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

base = Path(__file__).resolve().parent
with TemporaryDirectory() as temp:
    raiz = Path(temp)
    for nome in ['gerar.py','editorial.py','config.yaml','imagens.py','planos.py']:
        shutil.copy(base/nome,raiz)
    def executar(*args):
        subprocess.run([sys.executable,'gerar.py','--todos','--pular-aprovados',*args],
                       cwd=raiz,check=True)
    for ep in ['ep01','ep02']:
        p = raiz/'episodios'/ep
        p.mkdir(parents=True)
        shutil.copy(base/'episodios'/ep/'post.json',p)
        (p/'roteiro.json').write_text('inválido' if ep=='ep01' else '[]')
    controle = raiz/'controle.csv'
    controle.write_text('episódio;status;data de postagem\nep01; APROVADO ;15/12/2026\n',encoding='utf-8-sig')
    executar('--posts')
    assert not (raiz/'episodios/ep01/post.txt').exists()
    assert (raiz/'episodios/ep02/post.txt').read_text('utf8').startswith('Uma ligação')
    with controle.open(encoding='utf-8-sig') as f:
        linhas=list(csv.reader(f,delimiter=';'))
    assert linhas[1:]==[['ep01',' APROVADO ','15/12/2026'],['ep02','pendente','']]
    controle.write_text(controle.read_text('utf-8-sig').replace('pendente','aprovado'),encoding='utf-8-sig')
    executar()
    assert not list((raiz/'saida').glob('*.mp4'))
    print('Filtro e preservação de dados verificados.')

