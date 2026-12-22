from pathlib import Path
import subprocess

base = Path(__file__).resolve().parent
def baixar(repo, arquivo, destino):
    p = base / 'modelos' / destino / arquivo
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        return
    tmp = p.with_suffix(p.suffix + '.part')
    subprocess.run(['curl.exe','-fsSL','--retry','3','-o',str(tmp),
                    f'https://huggingface.co/{repo}/{arquivo}'], check=True)
    tmp.replace(p)

for ext in ['onnx','onnx.json']:
    baixar('rhasspy/piper-voices/resolve/main/pt/pt_BR/faber/medium',
           'pt_BR-faber-medium.' + ext, 'voz')
for nome in ['config.json','tokenizer.json','vocabulary.txt','model.bin']:
    baixar('Systran/faster-whisper-base/resolve/main', nome, 'base')
print('Modelos prontos.')

