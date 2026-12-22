"""Biblioteca de prompts e referências aprovadas localmente."""
import json
import re
import secrets
from datetime import datetime
from pathlib import Path
from PIL import Image

CAMPOS = {'expressao':'expressoes','cenario':'cenarios','objeto':'objetos',
          'acao':'acoes','camera':'cameras','luz':'luzes'}
EXT = ('.png','.jpg','.jpeg','.webp')


def ler(path):
    try:
        return json.loads(path.read_text('utf-8-sig'))
    except json.JSONDecodeError as e:
        raise ValueError(f'{path}, linha {e.lineno}, coluna {e.colno}: {e.msg}') from e


def salvar(path,valor):
    tmp = path.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(valor,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    tmp.replace(path)


def texto(valor,campo):
    if isinstance(valor,dict):
        valor = valor.get('prompt')
    if not isinstance(valor,str) or not valor.strip():
        raise ValueError(f'{campo} precisa de texto ou de um objeto com prompt')
    return valor.strip()


def carregar():
    arq = Path('biblioteca.json')
    if not arq.is_file():
        raise ValueError('Falta biblioteca.json na raiz. Use sua biblioteca ou copie biblioteca.exemplo.json.')
    b = ler(arq)
    if not isinstance(b,dict):
        raise ValueError('biblioteca.json deve ser um objeto')
    for k in ('style_base','negative_base','negative_cenario_vazio','negative_retrato'):
        if not isinstance(b.get(k),str):
            raise ValueError(f'biblioteca.json: falta texto em {k}')
    for k in ('personagens',*CAMPOS.values()):
        if not isinstance(b.get(k,{}),dict):
            raise ValueError(f'biblioteca.json: {k} deve ser um catálogo por ID')
    if 'personagens' not in b:
        raise ValueError('biblioteca.json: falta o catálogo personagens')
    return b


def campo(b,k,v):
    if v is None or v=='':
        return ''
    if not isinstance(v,str):
        raise ValueError(f'{k} deve ser texto ou ID')
    v = v.strip()
    chave = v.removeprefix('@')
    tabela = b.get(CAMPOS[k],{})
    if chave in tabela:
        return texto(tabela[chave],f'{CAMPOS[k]}.{chave}')
    if v.startswith('@') or re.fullmatch('[A-Z][A-Z0-9_]*',v):
        raise ValueError(f'{k}: ID {chave} ausente em {CAMPOS[k]}')
    return v


def referencia(nome):
    pasta = Path('referencias')/nome
    arquivos = sorted((p for p in pasta.glob('*') if p.is_file() and p.suffix.lower() in EXT),
                      key=lambda p:(p.stem.casefold()!='principal',p.name.casefold()))
    if arquivos:
        try:
            with Image.open(arquivos[0]) as im:
                im.verify()
        except OSError as e:
            raise ValueError(f'Referência inválida: {arquivos[0]}') from e
        return arquivos[0]


def compor(b,p,usar_ref=True):
    ids = p.get('personagens',[])
    if not isinstance(ids,list) or any(not isinstance(x,str) or not re.fullmatch(r'[\w-]+',x) for x in ids):
        raise ValueError('personagens deve ser uma lista de IDs, por exemplo ["CLARA"] ou []')
    if len(set(ids))!=len(ids):
        raise ValueError('personagens contém IDs repetidos')
    principal = p.get('principal',ids[0] if ids else None)
    if (ids or principal is not None) and principal not in ids:
        raise ValueError('principal deve constar em personagens')
    partes = [b['style_base']]
    for nome in ids:
        if nome not in b['personagens']:
            raise ValueError(f'personagem {nome} ausente na biblioteca')
        partes.append(texto(b['personagens'][nome],f'personagens.{nome}'))
    for k in CAMPOS:
        valor = p.get(k,p.get('prompt_imagem') if k=='acao' else None)
        partes.append(campo(b,k,valor))
    neg = [b['negative_base']]
    if not ids:
        neg.append(b['negative_cenario_vazio'])
    elif len(ids)==1:
        neg.append(b['negative_retrato'])
    elif usar_ref:
        print(f'Aviso: IP-Adapter limitado ao principal {principal}. Os demais dependem do texto.')
    ref = referencia(principal) if principal and usar_ref else None
    if principal and usar_ref and not ref:
        print(f'Aviso: sem referência aprovada em referencias/{principal}. Usando só texto.')
    return ', '.join(filter(None,partes)), ', '.join(filter(None,neg)), ref


def candidatas(nome,c):
    from comfy import gerar_imagem
    b = carregar()
    poses = [('frontal','front view','neutral expression'),
             ('45_graus','three-quarter view, 45 degree angle','neutral expression'),
             ('perfil','side profile','neutral expression'),
             ('alegria','front view','joyful smile'),
             ('medo','front view','frightened expression'),
             ('tristeza','front view','sad expression')]
    pasta = Path('candidatas')/nome/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    itens = []
    for i,(tag,angulo,expressao) in enumerate(poses,1):
        p = dict(personagens=[nome],expressao=expressao,cenario='plain neutral backdrop',
                 camera='centered head and shoulders portrait, '+angulo,luz='soft studio light')
        pos,neg,_ = compor(b,p,False)
        seed = secrets.randbits(48)
        arq = pasta/f'{i:02}_{tag}.png'
        gerar_imagem(arq,c,pos,neg,seed)
        itens.append(dict(arquivo=arq.name,seed=seed,positivo=pos,negativo=neg))
        salvar(pasta/'manifesto.json',itens)
        print(arq,flush=True)
    print(f'Copie apenas imagens aprovadas para referencias/{nome}/')

