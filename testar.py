"""Executar após gerar ep01. Teste isolado, sem ComfyUI real."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import av
import gerar
import comfy

origem = Path('episodios/ep01')
class Servidor(BaseHTTPRequestHandler):
    def enviar(self,obj):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(obj if isinstance(obj,bytes) else json.dumps(obj).encode())

    def do_POST(self):
        dados = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.server.grafo = dados['prompt']
        self.enviar({'prompt_id':'teste'})

    def do_GET(self):
        if self.path.startswith('/history/'):
            self.enviar({'teste':{'outputs':{'7':{'images':[{'filename':'a.png'}]}}}})
        else:
            self.enviar((origem/'imagens/001.png').read_bytes())


with TemporaryDirectory(dir='cache') as tmp, HTTPServer(('127.0.0.1',0),Servidor) as s:
    threading.Thread(target=s.serve_forever,daemon=True).start()
    pasta = Path(tmp)
    c = gerar.cfg['comfy']
    c.update(ativo=True,porta=s.server_port)
    (pasta/'roteiro.json').write_bytes((origem/'roteiro.json').read_bytes())
    gerar.cache = pasta
    gerar.cfg['encoder'] = 'cpu'
    musica = pasta/'tom.wav'
    gerar.executar('-f','lavfi','-i','sine=frequency=220:duration=1',musica)
    gerar.cfg['musica'] = str(musica)
    # Redirecionar a saída de teste para a pasta temporária.
    gerar.destino = pasta
    gerar.episodio(pasta)
    s.shutdown()
    assert 'Lia' in s.grafo['2']['inputs']['text']
    assert '12' not in s.grafo
    arquivo = pasta/(pasta.name+'.mp4')
    for tipo in ['audio','video']:
        with av.open(str(arquivo)) as filme:
            frames = sum(1 for _ in filme.decode(**{tipo:0}))
            assert frames > 0
            print(tipo,frames)


