from difflib import SequenceMatcher
import re


def alinhar(itens,texto,d):
    """Manter a grafia do roteiro e interpolar trechos com palavras omitidas."""
    palavras = texto.split()
    if len(itens)==len(palavras):
        return [(a,b,t) for (a,b,_),t in zip(itens,palavras)]
    def normalizar(t):
        return re.sub(r'[^\w]', '', t.casefold())
    seq = SequenceMatcher(None,[normalizar(t) for _,_,t in itens],
                          list(map(normalizar,palavras)),autojunk=False)
    # Fronteiras das palavras reconhecidas, em segundos.
    limites = [0.0]+[a for a,_,_ in itens[1:]]+[d]
    pontos = {0:0.0,len(palavras):d}
    for i,j,k in seq.get_matching_blocks():
        for n in range(k):
            if j+n and i+n:
                pontos[j+n] = limites[i+n]
    saida = []
    indices = sorted(pontos)
    for a,b in zip(indices,indices[1:]):
        passo = (pontos[b]-pontos[a])/(b-a)
        for i in range(a,b):
            inicio = pontos[a]+(i-a)*passo
            saida.append((inicio,inicio+passo,palavras[i]))
    return saida

