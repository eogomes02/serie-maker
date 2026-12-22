"""Cliente local do ComfyUI. O grafo básico não depende da extensão IP-Adapter."""
import http.client
import json
import time
import uuid
from urllib.parse import urlencode
from pathlib import Path
from io import BytesIO
from PIL import Image


def requisicao(c, caminho, dados=None, tipo='application/json'):
    con = http.client.HTTPConnection('127.0.0.1',int(c['porta']),timeout=60)
    try:
        body = json.dumps(dados).encode() if isinstance(dados,dict) else dados
        con.request('POST' if body else 'GET',caminho,body,{'Content-Type':tipo})
        res = con.getresponse()
        bruto = res.read()
        if res.status != 200:
            raise RuntimeError(f'ComfyUI {res.status} {bruto[:600]}')
        return bruto if caminho.startswith('/view?') else json.loads(bruto)
    except ConnectionRefusedError as exc:
        raise RuntimeError(f"Abra o ComfyUI local na porta {c['porta']}") from exc
    finally:
        con.close()


def enviar(c, arquivo):
    import hashlib
    dados = arquivo.read_bytes()
    nome = 'serie_'+hashlib.sha256(dados).hexdigest()+arquivo.suffix.lower()
    marca = uuid.uuid4().hex
    prefixo = (f'--{marca}\r\nContent-Disposition: form-data; name="image"; '
               f'filename="{nome}"\r\nContent-Type: application/octet-stream\r\n\r\n')
    body = prefixo.encode()+dados+f'\r\n--{marca}--\r\n'.encode()
    resp = requisicao(c,'/upload/image',body,'multipart/form-data; boundary='+marca)
    return '/'.join(filter(None,[resp.get('subfolder'),resp['name']]))


def montar(c, positivo, negativo, seed, ref=None):
    modelo = Path(__file__).with_name('personagem_api.json')
    g = json.loads(modelo.read_text('utf-8-sig'))
    g['1']['inputs']['ckpt_name'] = c['checkpoint']
    g['2']['inputs']['text'] = positivo
    g['3']['inputs']['text'] = negativo
    g['4']['inputs'].update(width=c['width'],height=c['height'])
    g['5']['inputs'].update(seed=seed,steps=c['steps'],cfg=c['cfg'],sampler_name=c['sampler'])
    if ref is None:
        g = {k:v for k,v in g.items() if int(k)<=7}
        g['5']['inputs']['model'] = ['1',0]
    else:
        nome,w,h = ref
        lado = min(w,h)
        g['8']['inputs']['image'] = nome
        g['9']['inputs'].update(x=(w-lado)//2,y=(h-lado)//2,width=lado,height=lado)
        g['12']['inputs']['weight'] = c['peso_ipadapter']
    return g


def gerar_imagem(p, c, positivo, negativo, seed, referencia=None):
    if not c['ativo']:
        raise ValueError('Ative comfy.ativo no config.yaml para gerar imagens')
    ref = None
    if referencia:
        with Image.open(referencia) as im:
            ref = (enviar(c,referencia),*im.size)
    grafo = montar(c,positivo,negativo,seed,ref)
    uid = requisicao(c,'/prompt',{'prompt':grafo})['prompt_id']
    fim = time.monotonic()+1200
    while time.monotonic()<fim:
        item = requisicao(c,'/history/'+uid).get(uid)
        if item:
            if item.get('status',{}).get('status_str')=='error':
                raise RuntimeError(f'Falha do ComfyUI no pedido {uid}. Confira o console.')
            info = item['outputs']['7']['images'][0]
            query = {k:info[k] for k in ('filename','type','subfolder') if k in info}
            dados = requisicao(c,'/view?'+urlencode(query))
            p.parent.mkdir(parents=True,exist_ok=True)
            tmp = p.with_suffix('.part')
            with Image.open(BytesIO(dados)) as im:
                if im.convert('L').getextrema() == (0,0):
                    raise RuntimeError('ComfyUI devolveu uma imagem preta. Confira o log antes de repetir.')
                fmt = {'.png':'PNG','.jpg':'JPEG','.jpeg':'JPEG','.webp':'WEBP'}[p.suffix.lower()]
                im.convert('RGB').save(tmp,format=fmt,quality=95)
            tmp.replace(p)
            return p
        time.sleep(.5)
    raise TimeoutError('ComfyUI excedeu 20 minutos.')

