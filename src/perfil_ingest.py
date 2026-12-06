import base64, hashlib, json, os, sys, time, urllib.parse, urllib.request, urllib.error
from datetime import datetime, timezone

PASTA = os.path.dirname(os.path.abspath(__file__))
ENV = os.path.join(PASTA, ".env")
ARQUIVO_MANIFESTO = os.path.join(PASTA, "MANIFESTO.md")
AUDITORIA = os.path.join(PASTA, "..", "auditoria_perfis.jsonl")
COMMIT_MSG = "Manifesto de Articulacao v2.0 - Aresta 3"

def carregar_env():
    if not os.path.exists(ENV):
        print("[ERRO] .env nao encontrado em:", ENV)
        sys.exit(1)
    cfg = {}
    for linha in open(ENV, encoding="utf-8-sig"):
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            k, v = linha.split("=", 1)
            cfg[k.strip()] = v.strip()
    return cfg

def auditar(acao, detalhe, ok=True):
    reg = {"quando": datetime.now(timezone.utc).isoformat(),
           "acao": acao, "detalhe": detalhe, "ok": ok}
    with open(AUDITORIA, "a", encoding="utf-8") as f:
        f.write(json.dumps(reg, ensure_ascii=False) + "\n")

def api(url, dados=None, token=None, metodo=None):
    req = urllib.request.Request(url, method=metodo or ("POST" if dados else "GET"))
    req.add_header("Accept", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    if dados is not None:
        corpo = json.dumps(dados).encode("utf-8")
        req.add_header("Content-Type", "application/json")
        req.data = corpo
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8") or "{}")

def ler_manifesto():
    if not os.path.exists(ARQUIVO_MANIFESTO):
        print("[ERRO] MANIFESTO.md nao encontrado em:", ARQUIVO_MANIFESTO)
        sys.exit(1)
    texto = open(ARQUIVO_MANIFESTO, encoding="utf-8-sig").read()
    sha256 = hashlib.sha256(texto.encode("utf-8")).hexdigest()
    return texto, sha256

def verificar_igual(url_api, token, caminho_branch):
    st, dados = api(url_api + caminho_branch, token=token)
    if st == 200 and isinstance(dados, dict):
        remoto = base64.b64decode(dados.get("content", "")).decode("utf-8")
        return remoto == ler_manifesto()[0]
    return False

def publicar_forgejo(base, repo, token, texto, executar):
    if verificar_igual(base, token, repo + "/contents/MANIFESTO.md"):
        print("  [OK] ja' publicado com conteudo identico (idempotente)")
        auditar("forgejo_igual", repo)
        return True
    if not executar:
        print("  [DRY-RUN] publicaria MANIFESTO.md em", repo)
        return None
    url = base + repo + "/contents/MANIFESTO.md"
    b64 = base64.b64encode(texto.encode("utf-8")).decode("ascii")
    st, dados = api(url, dados={"content": b64, "message": COMMIT_MSG}, token=token, metodo="PUT")
    if st in (200, 201):
        print("  [PUBLICADO]", repo)
        auditar("forgejo_publicado", repo)
        return True
    st2, atual = api(url, token=token)
    if st2 == 200 and isinstance(atual, dict):
        st3, _ = api(url, dados={"content": b64, "message": COMMIT_MSG,
                                 "sha": atual.get("sha")}, token=token, metodo="PUT")
        if st3 in (200, 201):
            print("  [ATUALIZADO]", repo)
            auditar("forgejo_atualizado", repo)
            return True
    print("  [ERRO]", repo, st, str(dados)[:200])
    auditar("forgejo_erro", repo + " " + str(st), ok=False)
    return False

def publicar_zenodo(token, texto, executar):
    if not executar:
        print("  [DRY-RUN] criaria registo novo na community associacaomilk")
        return None
    st, dep = api("https://zenodo.org/api/deposit/depositions?new=",
                  dados={"metadata": {
                      "title": "Manifesto de Articulacao MILK v2.0 - Aresta 3",
                      "upload_type": "publication",
                      "publication_type": "other",
                      "description": texto[:9000],
                      "creators": [
                          {"name": "Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer)",
                           "orcid": "0009-0007-6892-6570"},
                          {"name": "Nuno Filipe Fernandes Vieira Cabral e Araujo (Nuno A.)",
                           "orcid": "0009-0009-1781-4020"}],
                      "communities": [{"identifier": "associacaomilk"}],
                      "license": "CC-BY-4.0"}},
                  token=token)
    if st not in (200, 201) or not isinstance(dep, dict):
        print("  [ERRO Zenodo]", st, str(dep)[:200]); auditar("zenodo_erro", str(st), ok=False)
        return False
    ide = dep.get("id")
    print("  [DEPOSITO CRIADO] id", ide)
    req = urllib.request.Request(
        "https://zenodo.org/api/deposit/depositions/%s/files" % ide,
        method="POST")
    req.add_header("Authorization", "Bearer " + token)
    import io, uuid
    limite = "milk" + uuid.uuid4().hex
    corpo = io.BytesIO()
    corpo.write(("--" + limite + "\r\n"
                 "Content-Disposition: form-data; "
                 'name="file"; filename="MANIFESTO.md"\r\n'
                 "Content-Type: text/markdown\r\n\r\n").encode("utf-8"))
    corpo.write(texto.encode("utf-8"))
    corpo.write(("\r\n--" + limite + "--\r\n").encode("utf-8"))
    req.add_header("Content-Type", "multipart/form-data; boundary=" + limite)
    req.data = corpo.getvalue()
    try:
        urllib.request.urlopen(req, timeout=90)
    except urllib.error.HTTPError as e:
        print("  [ERRO ficheiro]", e.code); auditar("zenodo_ficheiro_erro", str(e.code), ok=False)
        return False
    stp, pub = api("https://zenodo.org/api/deposit/depositions/%s/actions/publish" % ide,
                  dados={}, token=token, metodo="POST")
    if stp in (200, 201) and isinstance(pub, dict) and pub.get("doi"):
        print("  [DOI]", pub.get("doi")); auditar("zenodo_publicado", pub.get("doi"))
        return True
    print("  [ERRO publish]", stp, str(pub)[:200]); auditar("zenodo_publish_erro", str(stp), ok=False)
    return False

def garantir_swh(sha256, executar):
    origens = ["github.com/milkivc/associacaomilk",
               "codeberg.org/associacaomilk/associacaomilk"]
    for o in origens:
        if not executar:
            print("  [DRY-RUN] pediria ao SWH para arquivar", o)
            continue
        url_swh = ("https://archive.softwareheritage.org/api/1/origin/save/"
                   + urllib.parse.quote("https://" + o, safe="") + "/post/")
        st, r = api(url_swh, dados={})
        print("  [SWH]", o, "->", st, str(r.get("save_request_status", r))[:60])
        auditar("swh_pedido", o + " " + str(st))
    registo = os.path.join(PASTA, "..", "MANIFEST_SHA256_PERFIS.txt")
    with open(registo, "a", encoding="utf-8") as f:
        f.write("%s  MANIFESTO.md  Aresta3  %s\n" % (
            datetime.now(timezone.utc).isoformat(), sha256))
    print("  [SHA-256]", sha256[:16] + "... gravado em MANIFEST_SHA256_PERFIS.txt")

def main():
    args = set(sys.argv[1:])
    executar = "--executar" in args
    so_arquivo = "--arquivo" in args
    so_verificar = "--verificar" in args
    cfg = carregar_env()
    texto, sha256 = ler_manifesto()
    print("MANIFESTO.md carregado | SHA-256:", sha256[:16] + "...")
    if so_verificar:
        print("Token Codeberg:", "presente" if cfg.get("MILK_CODEBERG_TOKEN") else "FALTA")
        print("Token GitHub:  ", "presente" if cfg.get("MILK_GITHUB_TOKEN") else "FALTA")
        print("Token Zenodo:  ", "presente" if cfg.get("MILK_ZENODO_TOKEN") else "FALTA")
        return
    if not so_arquivo:
        print("\n1/4 Codeberg (casa soberana):")
        if cfg.get("MILK_CODEBERG_TOKEN"):
            publicar_forgejo("https://codeberg.org/api/v1/repos/",
                            cfg.get("MILK_CODEBERG_REPO", ""),
                            cfg["MILK_CODEBERG_TOKEN"], texto, executar)
        else:
            print("  [FALTA TOKEN] MILK_CODEBERG_TOKEN no .env")
        print("2/4 GitHub (espelho):")
        if cfg.get("MILK_GITHUB_TOKEN"):
            publicar_forgejo("https://api.github.com/repos/",
                            cfg.get("MILK_GITHUB_REPO", ""),
                            cfg["MILK_GITHUB_TOKEN"], texto, executar)
        else:
            print("  [FALTA TOKEN] MILK_GITHUB_TOKEN no .env")
        print("3/4 Zenodo (DOI):")
        if cfg.get("MILK_ZENODO_TOKEN"):
            publicar_zenodo(cfg["MILK_ZENODO_TOKEN"], texto, executar)
        else:
            print("  [FALTA TOKEN] MILK_ZENODO_TOKEN no .env")
    print("4/4 Software Heritage + SHA-256:")
    garantir_swh(sha256, executar or so_arquivo)
    print("\nFeito. ORCID: liga o DOI do Zenodo nos 2 perfis (1 clique cada) - "
          "ORCID 0009-0007-6892-6570 e 0009-0009-1781-4020.")

if __name__ == "__main__":
    main()




