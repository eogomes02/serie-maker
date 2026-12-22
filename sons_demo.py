"""Cria trilha e efeitos originais do ep02 por síntese local."""
from pathlib import Path
import numpy as np
import wave

rate = 48000
base = Path(__file__).resolve().parent / 'episodios/ep02'
(base/'sfx').mkdir(exist_ok=True)
rng = np.random.default_rng(42)

def salvar(nome, sinal):
    with wave.open(str(base/nome), 'wb') as w:
        w.setparams((1,2,rate,0,'NONE',''))
        w.writeframes((sinal*28500/max(abs(sinal))).astype('<i2').tobytes())

t = np.arange(rate*10)/rate
def nota(freq, tempo):
    return np.sin(2*np.pi*freq*tempo)

musica = (nota(73.4,t)+0.55*nota(110,t)+0.4*nota(146.8,t))*np.sin(np.pi*t/10)**0.5
for i,f in enumerate([293.66,440,349.23,329.63,293.66,440,466.16,220]):
    u = np.maximum(0,t-i*1.25)
    musica += (nota(f,u)+.22*nota(2.01*f,u))*np.exp(-2*u)*np.minimum(1,u*28)
salvar('musica.wav',musica*np.minimum(1,(10-t)*4))
t=t[:rate]
salvar('sfx/toque.wav',sum(nota(f,t)*np.exp(-5*t) for f in [880,1320,1760]))
salvar('sfx/chave.wav',sum(nota(f,t)*np.exp(-11*t) for f in [1800,2451,3567]))
vento=np.convolve(rng.normal(size=rate),np.ones(60)/60,'same')
salvar('sfx/vento.wav',vento*np.sin(np.pi*t)**3)
salvar('sfx/porta.wav',(nota(95-50*t,t)+2*vento)*np.exp(-12*t))


