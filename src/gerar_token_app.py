import json, time, urllib.request, os
import jwt

PASTA = os.path.dirname(os.path.abspath(__file__))
ENV = os.path.join(PASTA, ".env")

def ler_env():
    cfg = {}
    for linha in open(ENV, encoding="utf-8-sig"):
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            k, v = linha.split("=", 1)
            cfg[k.strip()] = v.strip()
    return cfg

cfg = ler_env()
private_key = open(cfg["MILK_GH_PRIVATE_KEY_PATH"], "rb").read()
now = int(time.time())
token_jwt = jwt.encode({"iat": now - 60, "exp": now + 540, "iss": cfg["MILK_GH_APP_ID"]},
                       private_key, algorithm="RS256")
req = urllib.request.Request(
    "https://api.github.com/app/installations/%s/access_tokens" % cfg["MILK_GH_INSTALLATION_ID"],
    method="POST", data=b"")
req.add_header("Authorization", "Bearer " + token_jwt)
req.add_header("Accept", "application/vnd.github+json")
with urllib.request.urlopen(req, timeout=60) as r:
    resposta = json.loads(r.read().decode("utf-8"))
linhas = open(ENV, encoding="utf-8-sig").read().splitlines()
saida, ja = [], False
for l in linhas:
    if l.startswith("MILK_GITHUB_TOKEN="):
        saida.append("MILK_GITHUB_TOKEN=" + resposta["token"]); ja = True
    else:
        saida.append(l)
if not ja:
    saida.append("MILK_GITHUB_TOKEN=" + resposta["token"])
open(ENV, "w", encoding="utf-8").write("\n".join(saida) + "\n")
print("[OK] token de instalacao gravado no .env")
