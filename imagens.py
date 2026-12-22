"""Valida o episódio inteiro antes de enviar qualquer plano ao ComfyUI."""
from pathlib import Path
from time import perf_counter
import secrets
import math
from biblioteca import CAMPOS, EXT, carregar, compor, ler, salvar

VISUAIS = set(CAMPOS)|{'personagens','principal'}
CAMPOS_PLANO = VISUAIS|{'arquivo','prompt_imagem','seed','regerar','movimento','zoom',
                       'sfx','volume_sfx','transicao','duracao','duracao_aprox','narracao','id'}


def numero(obj,k,menor,maior,inteiro=False):
    if k not in obj:
        return
    v = obj[k]
    if type(v) not in ((int,) if inteiro else (int,float)) or not math.isfinite(v) or not menor<=v<=maior:
        raise ValueError(f'{k} deve ser {"inteiro" if inteiro else "número"} de {menor} a {maior}')


def validar_config(c):
    for k in ('width','height','steps','cfg','peso_ipadapter','sampler','checkpoint','porta','ativo'):
        if k not in c:
            raise ValueError(f'config.yaml: falta comfy.{k}')
    for k in ['width','height']:
        numero(c,k,64,16384,True)
        if c[k]%8:
            raise ValueError(f'config.yaml: {k} deve ser múltiplo de 8')
    numero(c,'steps',1,10000,True)
    numero(c,'cfg',0,100)
    numero(c,'peso_ipadapter',0,5)
    if not isinstance(c['sampler'],str) or not c['sampler'].strip():
        raise ValueError('config.yaml: sampler deve ser texto')


def preparar(pasta,config,so_imagens=False,validar=False):
    from comfy import gerar_imagem
    validar_config(config)
    arquivo = pasta/'roteiro.json'
    original = ler(arquivo)
    cenas = original
    if isinstance(original,dict) and 'narracao' in original:
        cenas = [original]
    elif isinstance(original,dict):
        cenas = original.get('cenas',original.get('planos'))
    if not isinstance(cenas,list) or not cenas:
        raise ValueError('roteiro.json: use uma lista de planos ou cenas não vazia')
    lib = None
    normalizado,tarefas = [],{}
    local = ''
    try:
        for i,c in enumerate(cenas,1):
            local = f'cena {i}'
            if not isinstance(c,dict):
                raise ValueError('esperado um objeto JSON')
            if not so_imagens and (not isinstance(c.get('narracao'),str) or not c['narracao'].strip()):
                raise ValueError('narracao obrigatória para montar o vídeo')
            for k in ['duracao','duracao_aprox']:
                numero(c,k,.001,86400)
            if 'imagens' in c and 'planos' in c:
                raise ValueError('escolha uma única lista, imagens ou planos')
            unico = 'imagens' not in c and 'planos' not in c
            if not unico and VISUAIS.intersection(c):
                raise ValueError('coloque os campos visuais em cada plano da cena')
            lista = c.get('imagens',c.get('planos',[c]))
            if not isinstance(lista,list) or not lista:
                raise ValueError('lista de planos vazia ou inválida')
            cena = dict(c,imagens=[])
            normalizado.append(cena)
            for j,obj in enumerate(lista,1):
                local = f'cena {i}, plano {j}'
                p = {'arquivo':obj} if isinstance(obj,str) else obj
                if not isinstance(p,dict):
                    raise ValueError('use um objeto ou nome de arquivo')
                extra = set(p)-CAMPOS_PLANO
                if extra:
                    raise ValueError('campos desconhecidos: '+', '.join(sorted(extra)))
                if not isinstance(p.get('regerar',False),bool):
                    raise ValueError('regerar exige true ou false')
                numero(p,'seed',0,2**64-1,True)
                numero(p,'zoom',.1,.25)
                numero(p,'volume_sfx',0,100)
                if p.get('movimento','zoom_in') not in ('zoom_in','zoom_out','esquerda','direita','cima','baixo','shake'):
                    raise ValueError('movimento de câmera inválido')
                if p.get('transicao','corte') not in ('corte','flash'):
                    raise ValueError('transicao deve ser corte ou flash')
                if 'sfx' in p and (not isinstance(p['sfx'],str) or not (pasta/'sfx'/p['sfx']).is_file()):
                    raise ValueError(f"efeito sfx ausente: {p['sfx']}")
                raiz = pasta/'imagens'
                prefixo = f'{i:03}' if unico else f'{i:03}_{j:03}'
                nome = p.get('arquivo',next((prefixo+e for e in EXT if (raiz/(prefixo+e)).is_file()),prefixo+'.png'))
                if not isinstance(nome,str) or not (raiz/nome).resolve().is_relative_to(raiz.resolve()) or Path(nome).suffix.lower() not in EXT:
                    raise ValueError(f'arquivo de imagem inválido: {nome}')
                dest = raiz/nome
                cena['imagens'].append(dict(p,arquivo=nome))
                precisa = not dest.is_file() or p.get('regerar',False)
                compacto = bool(VISUAIS.intersection(p))
                livre = p.get('prompt_imagem','')
                if not isinstance(livre,str):
                    raise ValueError('prompt_imagem deve ser texto')
                if compacto and 'personagens' not in p:
                    raise ValueError('informe personagens, use [] para cenário vazio')
                if compacto and not any(p.get(k) for k in (*CAMPOS,'prompt_imagem')):
                    raise ValueError('descreva o plano com cenario, acao, camera ou outro campo visual')
                if compacto or (livre and Path('biblioteca.json').exists()):
                    lib = lib or carregar()
                    prompt = compor(lib,p)
                elif livre.strip():
                    prompt = (livre.strip(),'',None)
                elif precisa and (dest not in tarefas or p.get('regerar')):
                    raise ValueError(f'{dest} requer prompt ou campos visuais')
                else:
                    prompt = None
                if dest in tarefas:
                    if not compacto and not livre and not p.get('regerar'):
                        continue
                    if tarefas[dest][1]:
                        raise ValueError(f'arquivo de geração repetido: {nome}')
                tarefas[dest] = (p,prompt,precisa,local)
    except ValueError as e:
        raise ValueError(f'roteiro.json, {local}: {e}') from e

    if validar:
        print(f'{pasta.name}: roteiro válido, {len(cenas)} cenas, {len(tarefas)} imagens distintas')
        return normalizado

    for dest,(p,prompt,precisa,local) in tarefas.items():
        if not precisa:
            print('Mantida:',dest,flush=True)
            continue
        t = perf_counter()
        forcar = p.get('regerar',False)
        seed = secrets.randbits(48) if forcar or 'seed' not in p else p['seed']
        pos,neg,ref = prompt
        try:
            gerar_imagem(dest,config,pos,neg,seed,ref)
        except Exception as e:
            raise RuntimeError(f'{local}, {dest}: {e}') from e
        p.update(seed=seed,regerar=False)
        salvar(arquivo,original)
        print('Regerada:' if forcar else 'Gerada:',dest,f'{perf_counter()-t:.2f}s',flush=True)
    return normalizado

