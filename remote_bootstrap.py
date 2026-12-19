"""Run inside a Colab kernel; TOKEN and PROXY_SOURCE are injected by launcher."""
import os
import json
import pathlib
import re
import shutil
import subprocess
import time
import urllib.request

p = pathlib.Path('/content/gcolab-agent')
p.mkdir(exist_ok=True)
(p / 'remote_proxy.py').write_text(PROXY_SOURCE)
if not shutil.which('zstd'):
    subprocess.run(['apt-get', 'update', '-qq'], check=True)
    subprocess.run(['apt-get', 'install', '-y', '-qq', 'zstd'], check=True)
if not shutil.which('ollama'):
    subprocess.run('curl -fsSL https://ollama.com/install.sh | sh', shell=True, check=True)
try:
    urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=3).close()
except Exception:
    env = dict(os.environ, OLLAMA_KEEP_ALIVE='-1')
    subprocess.Popen(['ollama', 'serve'], env=env, stdout=open(p/'ollama.log','a'), stderr=subprocess.STDOUT, start_new_session=True)
    for _ in range(60):
        try:
            urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=2).close()
            break
        except Exception:
            time.sleep(1)
    else:
        raise RuntimeError('Ollama did not start; inspect /content/gcolab-agent/ollama.log')
subprocess.run(['ollama', 'pull', 'eriktonon/deepseek-v4.1-flash-1017:9b'], check=True)
print('Loading and warming model on the GPU; this can take several minutes...', flush=True)
body = json.dumps({'model': 'eriktonon/deepseek-v4.1-flash-1017:9b',
                   'prompt': ('warmup ' * 512) + 'Reply READY.', 'think': False, 'stream': False,
                   'options': {'num_predict': 4}, 'keep_alive': -1}).encode()
request = urllib.request.Request('http://127.0.0.1:11434/api/generate', data=body,
                                 headers={'Content-Type': 'application/json'})
with urllib.request.urlopen(request, timeout=600) as response:
    response.read()
print('Model loaded.', flush=True)
if not (p/'cloudflared').exists():
    urllib.request.urlretrieve('https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64', p/'cloudflared')
    (p/'cloudflared').chmod(0o755)
env = dict(os.environ, GCOLAB_TOKEN=TOKEN)
subprocess.Popen(['python3', str(p/'remote_proxy.py')], env=env, stdout=open(p/'proxy.log','a'), stderr=subprocess.STDOUT, start_new_session=True)
log = p/'tunnel.log'
log.write_text('')
subprocess.Popen([str(p/'cloudflared'), 'tunnel', '--url', 'http://127.0.0.1:11435', '--no-autoupdate'], stdout=open(log,'a'), stderr=subprocess.STDOUT, start_new_session=True)
for _ in range(60):
    match = re.search(r'https://[a-z0-9-]+\.trycloudflare\.com', log.read_text())
    if match:
        print('GCOLAB_TUNNEL_URL=' + match.group(), flush=True)
        break
    time.sleep(1)
else:
    raise RuntimeError('Tunnel did not start; inspect /content/gcolab-agent/tunnel.log')
