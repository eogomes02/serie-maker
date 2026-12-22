import argparse
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import wave

os.chdir(Path(__file__).resolve().parent)
if sys.prefix == sys.base_prefix and Path('.venv/Scripts/python.exe').exists():
    sys.exit(subprocess.call(['.venv/Scripts/python.exe', 'gerar.py', *sys.argv[1:]]))

os.environ['HF_HUB_OFFLINE'] = '1'
import imageio_ffmpeg
import yaml

cfg = yaml.safe_load(Path('config.yaml').read_text('utf-8-sig'))
ff = shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe()
fps = 30
cache = Path('cache')
cache.mkdir(exist_ok=True)
destino = Path('saida')
destino.mkdir(exist_ok=True)


def chave(*args):
    return hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()[:24]


@lru_cache(None)
def hash_file(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def executar(*args):
    subprocess.run([ff,'-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)


def conferir_quadros(arquivo,esperado):
    import av
    with av.open(str(arquivo)) as video:
        stream = video.streams.video[0]
        qtd = stream.frames or sum(1 for _ in video.decode(video=0))
        if qtd != esperado:
            raise ValueError(f'{arquivo}: {qtd} quadros, esperados {esperado}')


@lru_cache(None)
def encoder():
    if cfg['encoder'] == 'auto':
        try:
            executar('-f','lavfi','-i','color=s=1080x1920','-frames:v',1,
                     '-c:v','h264_amf','-f','null','-')
            return 'h264_amf'
        except subprocess.CalledProcessError:
            print('AMF indisponível. Usando CPU.')
    return 'libx264'


@lru_cache(None)
def voz():
    from piper_tts import PiperVoice
    return PiperVoice.load(cfg['voz'])


@lru_cache(None)
def modelo():
    from faster_whisper import WhisperModel
    return WhisperModel(cfg['whisper'], device='cpu',compute_type='int8',
                        cpu_threads=6,local_files_only=True)


def audio(texto):
    v = cfg['voz']
    p = cache / (chave(texto,hash_file(v),hash_file(v+'.json'))+'.wav')
    if not p.exists():
        tmp = p.with_suffix('.tmp')
        with wave.open(str(tmp),'wb') as w:
            voz().synthesize_wav(texto,w)
        tmp.replace(p)
    with wave.open(str(p),'rb') as w:
        return p,w.getnframes()/w.getframerate()


def tempos(p):
    pasta = Path(cfg['whisper'])
    k = chave(hash_file(p),[(f.name,hash_file(f)) for f in sorted(pasta.iterdir()) if f.is_file()])
    arq = cache / (k+'.json')
    if not arq.exists():
        segmentos,_ = modelo().transcribe(str(p),language='pt',word_timestamps=True,
                                          condition_on_previous_text=False)
        itens = [(w.start,w.end,w.word.strip()) for s in segmentos for w in s.words]
        if not itens:
            raise ValueError(f'Whisper não reconheceu palavras em {p}')
        tmp = arq.with_suffix('.tmp')
        tmp.write_text(json.dumps(itens),encoding='utf8')
        tmp.replace(arq)
    return json.loads(arq.read_text('utf8'))


def hora(t):
    minutos,cs = divmod(round(t*100),6000)
    return f'{minutos//60}:{minutos%60:02}:{cs//100:02}.{cs%100:02}'


def cor(hexadecimal):
    r,g,b = bytes.fromhex(hexadecimal.lstrip('#'))
    return f'&H00{b:02X}{g:02X}{r:02X}'


def legenda(itens,duracao):
    c = cfg['legenda']
    s = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Default,{c['fonte']},{c['tamanho']},{cor(c['cor'])},&H00FFFFFF,{cor(c['borda'])},&H80000000,-1,0,0,0,100,100,0,0,1,{c['espessura']},2,2,45,45,{c['margem_inferior']},1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    grupos = []
    for i,(_,_,t) in enumerate(itens):
        if (not grupos or len(grupos[-1])==3 or itens[i-1][2].endswith(('.', '!', '?'))
                or sum(len(itens[j][2])+1 for j in grupos[-1])+len(t)>16):
            grupos.append([])
        grupos[-1].append(i)
    for grupo in grupos:
        for i in grupo:
            a,b,_ = itens[i]
            limite = itens[i+1][0] if i+1<len(itens) else duracao
            b = min(limite,duracao,max(b,a+.09))
            if b<=a:
                continue
            palavras = []
            for j in grupo:
                t = re.sub(r'[{}\\]', '', itens[j][2])
                if c['maiusculas']:
                    t = t.upper()
                palavras.append(t if j==i else r'{\1c&HFFFFFF&}'+t+r'{\r}')
            s += f"Dialogue: 0,{hora(a)},{hora(b)},Default,,0,0,0,,{' '.join(palavras)}\n"
    return s


def cena(pasta,n,c,inicio):
    from alinhar import alinhar
    from planos import dividir, filtro
    imagens = c['imagens']
    wav,d = audio(c['narracao'])
    sub = legenda(alinhar(tempos(wav),c['narracao'],d),d)
    cam = cfg['camera']
    planos = list(dividir(imagens,max(d,float(c.get('duracao',0))),fps,cam,inicio))
    frames = sum(p['frames'] for p in planos)
    fotos = [pasta/'imagens'/p['arquivo'] for p in planos]
    filtros = [f'[{i}:v]'+filtro(p,cam,fps)+f'[p{i}]' for i,p in enumerate(planos)]
    final = ''.join(f'[p{i}]' for i in range(len(planos)))
    final += f"concat=n={len(planos)}:v=1:a=0,fps={fps},tpad=stop_mode=clone:stop=3"
    if cam['vinheta']:
        final += f",vignette=angle={float(cam['vinheta'])}:eval=init"
    if cam['grain']:
        final += f",noise=alls={int(cam['grain'])}:allf=t+u"
    cod = encoder()
    k = chave('montagem2',[hash_file(p) for p in fotos],sub,filtros,final,cod)
    clip = cache/(k+'.mp4')
    print(f'{n:03} | {frames/fps:.2f}s | {len(planos)} planos | {cod}',
          'cache' if clip.exists() else 'renderizando',flush=True)
    if not clip.exists():
        ass = clip.with_suffix('.ass')
        ass.write_text(sub,encoding='utf8')
        filtros.append(final+f",ass={Path(os.path.relpath(ass)).as_posix()}[v]")
        tmp = clip.with_suffix('.tmp.mp4')
        entradas = [arg for foto in fotos for arg in ('-i',foto)]
        executar(*entradas,'-filter_complex',';'.join(filtros),'-map','[v]',
                 '-an','-frames:v',frames,'-c:v',cod,'-b:v','9M',tmp)
        conferir_quadros(tmp,frames)
        tmp.replace(clip)
    else:
        conferir_quadros(clip,frames)
    return clip,wav,frames,planos


def episodio(pasta,so_imagens=False,validar=False):
    from planos import mixagem
    from imagens import preparar
    roteiro = preparar(pasta,cfg['comfy'],so_imagens,validar)
    if so_imagens or validar:
        return
    cenas,efeitos = [],[]
    num = total = 0
    for i,c in enumerate(roteiro,1):
        clip,wav,frames,planos = cena(pasta,i,c,num)
        for p in planos:
            if p.get('sfx'):
                efeitos.append((pasta/'sfx'/p['sfx'],(total+p['inicio'])/fps,
                                p['frames']/fps,float(p.get('volume_sfx',cfg['volume_sfx']))))
        cenas.append((clip,wav,frames))
        num += len(planos)
        total += frames
    musica = pasta/'musica.wav' if (pasta/'musica.wav').is_file() else cfg.get('musica')
    k = chave([(v.name,hash_file(w)) for v,w,_ in cenas],hash_file(musica) if musica else '',
              cfg['volume'],[(hash_file(p),a,b,g) for p,a,b,g in efeitos])
    saida = destino/(pasta.name+'.mp4')
    marca = cache/(pasta.name+'.txt')
    if saida.exists() and marca.exists() and marca.read_text()==k:
        conferir_quadros(saida,total)
        print('Já pronto:',saida)
        return
    lista = cache/(pasta.name+'.ffconcat')
    lista.write_text(''.join(f"file '{v.name}'\n" for v,_,_ in cenas),encoding='ascii')
    mix = cache/(pasta.name+'.wav')
    with wave.open(str(mix),'wb') as out:
        for _,w,n in cenas:
            with wave.open(str(w),'rb') as f:
                if not out.getnframes():
                    out.setparams(f.getparams())
                padding = round(n*f.getframerate()/fps)-f.getnframes()
                out.writeframes(f.readframes(f.getnframes())+bytes(padding*f.getsampwidth()*f.getnchannels()))
    args = mixagem(musica,efeitos,cfg['volume'],total/fps)
    tmp = saida.with_suffix('.tmp.mp4')
    executar('-f','concat','-i',lista,'-i',mix,*args,'-c:v','copy','-c:a','aac',
             '-b:a','192k','-movflags','+faststart',tmp)
    conferir_quadros(tmp,total)
    tmp.replace(saida)
    marca.write_text(k)
    print('Pronto:',saida)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('ep',nargs='?')
    parser.add_argument('--todos',action='store_true')
    parser.add_argument('--pular-aprovados',action='store_true',help='Consulta o controle.csv antes de processar')
    parser.add_argument('--posts',action='store_true',help='Converte post.json em post.txt sem renderizar')
    parser.add_argument('--so-imagens',action='store_true',help='Prepara imagens sem áudio nem vídeo')
    parser.add_argument('--validar',action='store_true',help='Confere o roteiro sem gerar mídia')
    parser.add_argument('--referencias',metavar='PERSONAGEM',help='Gera seis candidatas para aprovação')
    a = parser.parse_args()
    if a.referencias is not None:
        if any([a.ep,a.todos,a.posts,a.so_imagens,a.validar,a.pular_aprovados]):
            parser.error('Use --referencias PERSONAGEM separadamente')
        from biblioteca import candidatas
        from imagens import validar_config
        try:
            validar_config(cfg['comfy'])
            candidatas(a.referencias,cfg['comfy'])
        except Exception as exc:
            parser.error(str(exc))
        sys.exit(0)
    if a.posts and (a.so_imagens or a.validar):
        parser.error('Escolha --posts ou --so-imagens')
    if a.todos == bool(a.ep) or (a.ep and not re.fullmatch('ep[0-9]+',a.ep)):
        parser.error('Use ep01 ou --todos')
    pastas = sorted(p.parent for p in Path('episodios').glob('ep*/roteiro.json')
                    if re.fullmatch('ep[0-9]+',p.parent.name)) if a.todos else [Path('episodios')/a.ep]
    if not pastas:
        parser.error('Nenhum episódio encontrado')
    from editorial import sincronizar, gerar_post
    try:
        status = sincronizar(pastas)
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
    erros = 0
    for pasta in pastas:
        if a.pular_aprovados and status.get(pasta.name) == 'aprovado':
            print(f'{pasta.name} aprovado, pulando.')
            continue
        try:
            if a.posts:
                print(gerar_post(pasta))
            else:
                episodio(pasta,a.so_imagens,a.validar)
        except Exception as e:
            print(f'{pasta}: {e}', file=sys.stderr)
            erros += 1
    sys.exit(bool(erros))











