"""Exercita o CLI e as chamadas HTTP em cópia temporária, sem GPU."""
import json
import shutil
import sys
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
import yaml
from biblioteca import ler, salvar

base = Path(__file__).resolve().parent
pedidos = []
uploads = []

class Servidor(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def resposta(self,dados):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(dados if isinstance(dados,bytes) else json.dumps(dados).encode())

    def do_POST(self):
        raw = self.rfile.read(int(self.headers['Content-Length']))
        if self.path=='/upload/image':
            uploads.append(raw)
            self.resposta({'name':'exemplo.png'})
        else:
            pedidos.append(json.loads(raw)['prompt'])
            self.resposta({'prompt_id':'mock'})

    def do_GET(self):
        if self.path.startswith('/history/'):
            self.resposta({'mock':{'outputs':{'7':{'images':[{'filename':'exemplo.png'}]}}}})
        else:
            self.resposta((base/'episodios/ep01/imagens/001.png').read_bytes())


with TemporaryDirectory() as tmp, HTTPServer(('127.0.0.1',0),Servidor) as servidor:
    threading.Thread(target=servidor.serve_forever,daemon=True).start()
    raiz = Path(tmp)
    for p in base.glob('*.py'):
        shutil.copy(p,raiz)
    shutil.copy(base/'personagem_api.json',raiz)
    shutil.copy(base/'biblioteca.exemplo.json',raiz/'biblioteca.json')
    b = ler(raiz/'biblioteca.json')
    c = yaml.safe_load((base/'config.yaml').read_text('utf8'))
    c['comfy'].update(porta=servidor.server_port,ativo=True,steps=11,cfg=5.2,sampler='heun')
    (raiz/'config.yaml').write_text(yaml.safe_dump(c),encoding='utf8')
    ep = raiz/'episodios/ep01'
    ep.mkdir(parents=True)
    arq = ep/'roteiro.json'

    def cli(*args,erro=False):
        r = subprocess.run([sys.executable,'gerar.py',*args],cwd=raiz,capture_output=True,
                           env={**__import__('os').environ,'PYTHONUTF8':'1'},encoding='utf8')
        assert bool(r.returncode)==erro,(r.stdout,r.stderr)
        return r.stdout+r.stderr

    cli('--referencias','CLARA')
    fotos = list((raiz/'candidatas/CLARA').rglob('*.png'))
    assert len(fotos)==6 and all('12' not in g for g in pedidos)
    assert not (raiz/'referencias/CLARA').exists()
    pasta = raiz/'referencias/CLARA'
    pasta.mkdir(parents=True)
    shutil.copy(fotos[0],pasta/'principal.png')
    dados = ler(base/'exemplos/roteiro_cenas.json')
    planos = dados[0]['planos']
    planos[-1]['camera']='INEXISTENTE'
    salvar(arq,dados)
    assert 'plano 3' in cli('ep01','--so-imagens',erro=True) and len(pedidos)==6
    planos[-1]['camera']='wide two shot'
    planos[1]['seed']=77
    salvar(arq,dados)
    assert 'limitado' in cli('ep01','--so-imagens')
    vazio,um,dois = pedidos[6:]
    assert len(uploads)==2 and '12' not in vazio and vazio['5']['inputs']['model']==['1',0]
    assert vazio['2']['inputs']['text']==', '.join([b['style_base'],b['cenarios']['ESTACAO'],b['objetos']['RELOGIO'],b['cameras']['ABERTO'],b['luzes']['NOITE']])
    assert vazio['3']['inputs']['text']==b['negative_base']+', '+b['negative_cenario_vazio']
    assert um['3']['inputs']['text']==b['negative_base']+', '+b['negative_retrato']
    assert dois['3']['inputs']['text']==b['negative_base']
    assert um['8']['inputs']['image']=='exemplo.png' and '12' in dois
    assert b['personagens']['MIGUEL'] in dois['2']['inputs']['text']
    assert um['5']['inputs']['seed']==77 and um['5']['inputs']['sampler_name']=='heun'
    assert um['5']['inputs']['steps']==11 and um['5']['inputs']['cfg']==5.2
    assert um['4']['inputs']['width']==768 and um['4']['inputs']['height']==1344
    dados = ler(arq)
    planos = dados[0]['planos']
    assert all(type(p['seed'])==int and p['regerar'] is False for p in planos)
    cli('ep01','--so-imagens')
    assert len(pedidos)==9
    planos[1]['regerar']=True
    salvar(arq,dados)
    servidor.shutdown()
    servidor.server_close()
    cli('ep01','--so-imagens',erro=True)
    assert ler(arq)[0]['planos'][1]['regerar'] is True
    with HTTPServer(('127.0.0.1',0),Servidor) as outro:
        threading.Thread(target=outro.serve_forever,daemon=True).start()
        c['comfy']['porta']=outro.server_port
        (raiz/'config.yaml').write_text(yaml.safe_dump(c),encoding='utf8')
        cli('ep01','--so-imagens')
        assert len(pedidos)==10
        novo = ler(arq)[0]['planos'][1]
        assert novo['seed']!=77 and novo['regerar'] is False
        shutil.copy(base/'exemplos/roteiro_planos.json',arq)
        cli('ep01','--validar')
        outro.shutdown()
    print('OK: seis candidatas, dois formatos, prompts, IP-Adapter, cache, falha e regeneração.')

