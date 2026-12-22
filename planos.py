import math


def dividir(imagens, segundos, fps, camera, inicio):
    """Distribuir quadros sem arredondar durações individuais."""
    if not imagens or not isinstance(imagens,list):
        raise ValueError('imagens precisa ser uma lista não vazia')
    total = max(math.ceil(segundos*fps-1e-8), len(imagens)*2*fps)
    alvo = float(camera['duracao_alvo'])
    if not 2 <= alvo <= 4:
        raise ValueError('duracao_alvo deve estar entre 2 e 4')
    qtd = max(len(imagens), math.ceil(total/(4*fps)),
              min(total//(2*fps), round(total/(alvo*fps))))
    if total >= 4*fps:
        qtd = max(2,qtd)
    ciclo = camera['movimentos']
    for i in range(qtd):
        obj = imagens[i%len(imagens)]
        p = {'arquivo':obj} if isinstance(obj,str) else dict(obj)
        j = inicio+i
        p.setdefault('movimento',ciclo[j%len(ciclo)])
        p.setdefault('transicao','corte')
        p['inicio'] = i*total//qtd
        p['frames'] = (i+1)*total//qtd-p['inicio']
        if j == 0:
            p['transicao'] = 'corte'
        yield p


def filtro(p,cam,fps):
    n = p['frames']
    t = f'(on/{n-1})'
    mov = p['movimento']
    dz = float(p.get('zoom',cam['zoom']))
    if not .1 <= dz <= .25:
        raise ValueError('zoom deve estar entre 0.10 e 0.25')
    z = str(1+dz)
    x,y = '(iw-iw/zoom)/2','(ih-ih/zoom)/2'
    if mov == 'zoom_in':
        z = f'1+{dz}*{t}'
    elif mov == 'zoom_out':
        z = f'1+{dz}*(1-{t})'
    elif mov in ('esquerda','direita'):
        x = '(iw-iw/zoom)*'+(t if mov=='direita' else f'(1-{t})')
    elif mov in ('cima','baixo'):
        y = '(ih-ih/zoom)*'+(t if mov=='baixo' else f'(1-{t})')
    elif mov == 'shake':
        a = min(20,max(0,float(cam['shake_px'])))*3/(1+dz)
        x += f'+{a}*sin(on*1.43)'
        y += f'+{a}*cos(on*1.19)'
    else:
        raise ValueError(f'Movimento inválido: {mov}')
    s = ("scale=3240:5760:force_original_aspect_ratio=increase,crop=3240:5760,"
         f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s=1080x1920:fps={fps},"
         f"trim=end_frame={n},setsar=1,format=yuv420p,setpts=PTS-STARTPTS")
    if p['transicao']=='flash':
        s += (f",drawbox=color=white@{float(cam['flash_opacidade'])}:t=fill:"
              f"enable='lt(n,{int(cam['flash_frames'])})'")
    elif p['transicao']!='corte':
        raise ValueError('Use corte ou flash')
    return s


def mixagem(musica,efeitos,volume,duracao):
    entradas = []
    filtros = ['[1:a]aresample=48000[voz]']
    labels = '[voz]'
    if musica:
        entradas.extend(['-stream_loop','-1','-i',musica])
        filtros.append(f'[2:a]aresample=48000,volume={float(volume)},'
                       f'afade=t=out:st={duracao-.45}:d=0.45[bg]')
        labels += '[bg]'
    for i,(arq,inicio,tempo,ganho) in enumerate(efeitos):
        entradas.extend(['-i',arq])
        idx = 2+int(bool(musica))+i
        filtros.append(f'[{idx}:a]aresample=48000,atrim=duration={tempo},asetpts=PTS-STARTPTS,'
                       f'afade=t=out:st={tempo-.05}:d=0.05,volume={ganho},'
                       f'adelay={round(inicio*48000)}S:all=1[s{i}]')
        labels += f'[s{i}]'
    if not entradas:
        return ['-map','0:v','-map','1:a','-ar',48000]
    filtros.append(f'{labels}amix=inputs={len(filtros)}:duration=first:normalize=0,'
                   'alimiter=limit=0.95:level=false:latency=true[a]')
    return entradas+['-filter_complex',';'.join(filtros),'-map','0:v','-map','[a]']


