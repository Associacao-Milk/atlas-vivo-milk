import re, json, urllib.request
txt = open(".env", encoding="utf-8").read()
tok = None
for m in re.finditer(r"^([A-Z_]+)=(.*)$", txt, re.M):
    if "ZENODO" in m.group(1):
        print(f"[.env] {m.group(1)} = {m.group(2)[:12]}...")
        if m.group(1) == "MILK_ZENODO_TOKEN":
            tok = m.group(2).strip()
if not tok:
    print("ERRO: nao existe linha MILK_ZENODO_TOKEN no .env!")
else:
    req = urllib.request.Request("https://zenodo.org/api/deposit/depositions",
        data=b"{}", method="POST",
        headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            print("[ZENODO OK] Deposito criado! Token valido com deposit:actions.")
            print(json.load(r))
    except urllib.error.HTTPError as e:
        print(f"[ZENODO {e.code}] {e.read().decode()[:500]}")
    req2 = urllib.request.Request("https://zenodo.org/api/deposit/depositions?q=&size=1",
        headers={"Authorization": f"Bearer {tok}"})
    try:
        with urllib.request.urlopen(req2) as r:
            print("[LEITURA OK] Token tem deposit:write.")
    except urllib.error.HTTPError as e:
        print(f"[LEITURA {e.code}] {e.read().decode()[:300]}")
