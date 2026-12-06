import time, json, urllib.request, jwt
from pathlib import Path
env = {}
for line in Path('.env').read_text(encoding='utf-8-sig', errors='ignore').splitlines():
    line = line.strip()
    if line and not line.startswith('#') and '=' in line:
        k, v = line.split('=', 1)
        env[k.strip()] = v.strip()
app_id = env.get('MILK_GITHUB_APP_ID') or env.get('MILK_GH_APP_ID')
pem = env['MILK_GH_PRIVATE_KEY_PATH']
key = Path(pem).read_text(encoding='utf-8-sig')
now = int(time.time())
j = jwt.encode({'iat': now-60, 'exp': now+600, 'iss': app_id}, key, algorithm='RS256')
def api(url):
    req = urllib.request.Request(url, headers={'Authorization': 'Bearer ' + j, 'Accept': 'application/vnd.github+json'})
    return json.load(urllib.request.urlopen(req))
app = api('https://api.github.com/app')
print('APP SLUG: ' + app['slug'])
insts = api('https://api.github.com/app/installations')
found = None
for i in insts:
    print('INSTALACAO: id=' + str(i['id']) + ' conta=' + i['account']['login'])
    if i['account']['login'].lower() == 'associacao-milk':
        found = i['id']
if found:
    req = urllib.request.Request('https://api.github.com/app/installations/' + str(found) + '/access_tokens', method='POST', headers={'Authorization': 'Bearer ' + j, 'Accept': 'application/vnd.github+json'})
    tok = json.load(urllib.request.urlopen(req))['token']
    Path('apptoken.txt').write_text(tok)
    for f in ['.env', 'src/.env']:
        p = Path(f)
        txt = p.read_text(encoding='utf-8-sig')
        import re
        txt = re.sub(r'MILK_GH_INSTALLATION_ID=.*', 'MILK_GH_INSTALLATION_ID=' + str(found), txt)
        p.write_text(txt, encoding='utf-8-sig')
    print('[OK] NOVO INSTALLATION ID: ' + str(found) + ' | token gravado | .env atualizado')
else:
    print('[FALTA GESTO] Abre no browser: https://github.com/apps/' + app['slug'] + '/installations/new')
    print('Escolhe a org Associacao-Milk > All repositories > Install. Depois corre este bloco de novo.')

