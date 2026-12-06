import re, time, json, subprocess, sys
try:
    import jwt
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pyjwt", "cryptography"], check=True)
    import jwt
import urllib.request

ENV = ".env"
PEM = r"C:\Users\Utilizador\Downloads\milk-ia-atlas-vivo-milkivc.2026-09-23.private-key.pem"
txt = open(ENV, encoding="utf-8").read()

def set_var(name, value):
    global txt
    if re.search(rf"^{name}=", txt, re.M):
        txt = re.sub(rf"^{name}=.*$", lambda m: f"{name}={value}", txt, flags=re.M)
    else:
        txt += f"\n{name}={value}"
    open(ENV, "w", encoding="utf-8").write(txt)

app_id = "5052910"
set_var("MILK_GH_APP_ID", app_id)
set_var("MILK_GH_PRIVATE_KEY_PATH", PEM)

def get_installation_id(pem):
    payload = {"iat": int(time.time()) - 60, "exp": int(time.time()) + 300, "iss": app_id}
    j = jwt.encode(payload, pem, algorithm="RS256")
    req = urllib.request.Request("https://api.github.com/app/installations",
        headers={"Authorization": f"Bearer {j}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)[0]["id"]

m = re.search(r"^MILK_GH_INSTALLATION_ID=(\d+)", txt, re.M)
inst = m.group(1) if m else None
if not inst:
    print("[1/4] A descobrir o numero da instalacao sozinho...")
    inst = str(get_installation_id(open(PEM).read()))
    set_var("MILK_GH_INSTALLATION_ID", inst)
print(f"[1/4] Instalacao: {inst}")

print("[2/4] A gerar token da App...")
payload = {"iat": int(time.time()) - 60, "exp": int(time.time()) + 300, "iss": app_id}
j = jwt.encode(payload, open(PEM).read(), algorithm="RS256")
req = urllib.request.Request(f"https://api.github.com/app/installations/{inst}/access_tokens",
    data=b"", method="POST",
    headers={"Authorization": f"Bearer {j}", "Accept": "application/vnd.github+json"})
with urllib.request.urlopen(req) as r:
    token = json.load(r)["token"]
set_var("MILK_GITHUB_TOKEN", token)
print("[2/4] Token gravado no .env ?")

print("[3/4] A publicar nos perfis...")
r = subprocess.run([sys.executable, "perfil_ingest.py", "--executar"])
print(f"[4/4] Terminou com codigo {r.returncode}")
