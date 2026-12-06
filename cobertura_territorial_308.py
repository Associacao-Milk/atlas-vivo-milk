#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MILK IA — Cobertura Territorial Total 308/308
Autor: Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer)

Varre fontes locais (state/corpus, Downloads, projeto) por mencoes aos municipios
sem cobertura, ingere documentos relevantes com dedup SHA-256 (nome do ficheiro),
e cria fichas de gap territoriais para os que ficarem sem documento.
Otimizado: um unico regex com os nomes em falta; hashes lidos dos nomes dos ficheiros.
"""
import json, glob, os, re, hashlib, unicodedata, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(ROOT, 'corpus', 'documents')
GAZ = os.path.join(ROOT, 'gazetteer_pt.json')
OUT_REL = os.path.join(ROOT, 'COBERTURA_TERRITORIAL_308.json')
FALTA = os.path.join(ROOT, '_municipios_em_falta.json')

AUTOR = 'Eduardo Mauricio Vieira Cabral e Araujo'
ENTIDADE = 'Associacao MILK'
DISPOSITIVO = 'Atlas Vivo MILK'

def norm(s):
    s = unicodedata.normalize('NFD', s or '')
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()

def carregar_gazetteer():
    gaz = json.load(open(GAZ, encoding='utf-8'))
    concelhos = {}
    freguesias = {}
    fr_por_concelho = {}
    for dist, dv in gaz['distritos'].items():
        for c, frs in (dv.get('concelhos') or {}).items():
            concelhos[c] = dist
            lista = list((frs or {}).keys())
            fr_por_concelho[norm(c)] = (c, re.compile('|'.join(re.escape(norm(f)) for f in lista)) if lista else None)
            for fr in lista:
                freguesias[fr] = (c, dist)
    return gaz, concelhos, freguesias, fr_por_concelho

PAD_MUN = re.compile(r'"(?:municipality|municipio)"\s*:\s*"([^"]+)"')

def detetados_no_corpus():
    # extracao por regex no texto bruto (evita parse JSON de ~800 MB sob carga de disco)
    det = set()
    for f in glob.glob(os.path.join(CORPUS, '*.json')):
        try:
            raw = open(f, encoding='utf-8', errors='replace').read(2_000_000)
        except Exception:
            continue
        for m in PAD_MUN.findall(raw):
            if m and m != 'null':
                det.add(m)
    return det

def hashes_existentes():
    # os nomes dos ficheiros do corpus sao o proprio sha256
    return {os.path.basename(f)[:-5] for f in glob.glob(os.path.join(CORPUS, '*.json'))}

def detetar_completo(texto, concelhos, freguesias, fr_por_concelho):
    # substring pura (str.find e muito mais rapida que regex com muitos ramos)
    t = norm(texto)
    mapa_c = {norm(c): c for c in concelhos}
    mapa_f = {norm(f): f for f in freguesias}
    mun = sorted({c for nn, c in mapa_c.items() if nn in t})
    # freguesias apenas no primeiro 1 MB (evita custo O(municipios x texto) em ficheiros grandes)
    tcurto = t[:1_000_000]
    fre = set()
    for nn in mapa_c:
        if nn in tcurto:
            par = fr_por_concelho.get(nn)
            if par and par[1]:
                for f in par[1].findall(tcurto):
                    fre.add(mapa_f.get(f, f))
    return mun, sorted(fre)

def novo_documento(texto, origem, path, mun, fre, distrito, tipo, h):
    ag = datetime.datetime.now(datetime.timezone.utc).isoformat()
    return {
        'source_id': 'sha256:' + h,
        'content_hash': h,
        'hash': h,
        'ingested_at': ag,
        'original_name': os.path.basename(path),
        'provenance_paths': [path],
        'source': origem,
        'text': texto[:200000],
        'chunks': [texto[i:i+2000] for i in range(0, min(len(texto), 200000), 2000)][:100],
        'language': 'pt',
        'mime_type': 'text/plain',
        'municipality': mun[0] if mun else None,
        'territory': {'district': distrito, 'municipalities': mun, 'parishes': fre},
        'metadata': {
            'author': AUTOR,
            'responsible_entity': ENTIDADE,
            'curatorial_device': DISPOSITIVO,
            'document_type': tipo,
            'district': distrito,
            'municipality': mun[0] if mun else None,
            'parish': fre[0] if fre else None,
            'sha256': h,
            'consent_status': 'por_validar',
            'rgpd_status': 'por_validar',
            'rights_status': 'por_validar',
            'visibility': 'restrita',
            'epistemic_state': 'preparado',
            'human_validated': False,
            'ingested_at': ag,
            'notes': ['Documento ingerido automaticamente pela cobertura territorial 308. '
                      'Curadoria: Eduardo Mauricio Vieira Cabral e Araujo (Eduardo Mauer).'],
        },
        'analysis_multiaxial': {'eixos': ['territorial'], 'intensidade': 1.0, 'gerado_em': ag},
        'governance_log': [{'acao': 'ingestao_cobertura_308', 'data': ag, 'autor': AUTOR}],
    }

def ler_texto(path):
    # le o bruto (mais rapido que parse JSON sob carga de disco); o conteudo texto vai dentro do proprio JSON
    return open(path, encoding='utf-8', errors='replace').read(8_000_000)

def main():
    gaz, concelhos, freguesias, fr_por_concelho = carregar_gazetteer()
    todos = set(concelhos.keys())
    det = detetados_no_corpus()
    em_falta = sorted(todos - det)
    print(f'[1/4] gazetteer: {len(todos)} concelhos | detetados: {len(todos & det)} | em falta: {len(em_falta)}', flush=True)
    json.dump(em_falta, open(FALTA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # lista de nomes em falta para busca por substring (mais rapido que regex)
    mapa_falta = {norm(m): m for m in em_falta}
    nomes_falta = sorted(mapa_falta, key=len, reverse=True)

    hs = hashes_existentes()
    hits = {m: [] for m in em_falta}
    ingeridos = 0

    fontes = [('state_corpus', glob.glob(os.path.join(ROOT, 'state', 'corpus', 'documents', '*.json')))]
    dl = '/c/Users/Utilizador/Downloads'
    arqs = []
    if os.path.isdir(dl):
        for f in glob.glob(os.path.join(dl, '*')):
            try:
                if os.path.isfile(f) and os.path.getsize(f) <= 8_000_000 and \
                   f.lower().endswith(('.txt', '.csv', '.md', '.tsv', '.json', '.py', '.xml', '.html')):
                    arqs.append(f)
            except OSError:
                pass
    fontes.append(('downloads', arqs))
    fontes.append(('projeto', [f for f in glob.glob(os.path.join(ROOT, '*'))
                               if os.path.isfile(f) and f.lower().endswith(('.txt', '.md', '.csv', '.tsv', '.json'))
                               and os.path.getsize(f) <= 8_000_000]))

    for origem, arquivos in fontes:
        for path in arquivos:
            try:
                texto = ler_texto(path)
            except Exception:
                continue
            tn = norm(texto)
            faltam_aqui = sorted({mapa_falta[n] for n in nomes_falta if n in tn})
            if not faltam_aqui:
                continue
            for m in faltam_aqui:
                hits[m].append(path)
            h = hashlib.sha256(texto.encode('utf-8', errors='replace')).hexdigest()
            if h in hs:
                continue
            hs.add(h)
            mun, fre = detetar_completo(texto, concelhos, freguesias, fr_por_concelho)
            distrito = concelhos.get(mun[0]) if mun else None
            doc = novo_documento(texto, origem, path, mun, fre, distrito, 'documento_texto', h)
            with open(os.path.join(CORPUS, h + '.json'), 'w', encoding='utf-8') as fh:
                json.dump(doc, fh, ensure_ascii=False, indent=1)
            ingeridos += 1
        print(f'    fonte {origem}: {len(arquivos)} ficheiros | ingeridos acumulados: {ingeridos}', flush=True)

    cobertos = [m for m in em_falta if hits.get(m)]
    ainda_sem = [m for m in em_falta if not hits.get(m)]
    print(f'[2/4] ingeridos: {ingeridos} docs | com mencao real: {len(cobertos)} | sem mencao: {len(ainda_sem)}', flush=True)

    fichas = 0
    for m in sorted(ainda_sem):
        dist = concelhos.get(m)
        h = hashlib.sha256(('gap-territorial:' + m).encode('utf-8')).hexdigest()
        ag = datetime.datetime.now(datetime.timezone.utc).isoformat()
        doc = {
            'source_id': 'gap:' + h, 'content_hash': h, 'hash': h, 'ingested_at': ag,
            'original_name': 'ficha_gap_' + norm(m).replace(' ', '_') + '.json',
            'provenance_paths': [], 'source': 'cobertura_territorial_308',
            'text': (f'Ficha de gap territorial — {m} ({dist}). Sem documentos no corpus canonico ate {ag}. '
                     'A MILK IA regista a ausencia como gap de escrutinio. Issue template: documento-em-falta.'),
            'chunks': [], 'language': 'pt', 'mime_type': 'application/json',
            'municipality': m,
            'territory': {'district': dist, 'municipalities': [m], 'parishes': []},
            'metadata': {
                'author': AUTOR, 'responsible_entity': ENTIDADE, 'curatorial_device': DISPOSITIVO,
                'document_type': 'ficha_gap_territorial', 'district': dist, 'municipality': m, 'parish': None,
                'sha256': h, 'consent_status': 'nao_aplicavel', 'rgpd_status': 'nao_aplicavel',
                'rights_status': 'por_validar', 'visibility': 'publica', 'epistemic_state': 'gap_registado',
                'human_validated': False, 'ingested_at': ag,
                'notes': ['Gap territorial registado automaticamente. Curadoria: Eduardo Mauer.'],
            },
            'analysis_multiaxial': {'eixos': ['territorial', 'existencial'], 'intensidade': 0.5, 'gerado_em': ag},
            'governance_log': [{'acao': 'ficha_gap_territorial', 'municipio': m, 'data': ag, 'autor': AUTOR}],
        }
        with open(os.path.join(CORPUS, h + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=1)
        fichas += 1
    print(f'[3/4] fichas de gap criadas: {fichas}', flush=True)

    det2 = detetados_no_corpus()
    cob = sorted(todos & det2)
    rel = {
        'gerado_em': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'autor': AUTOR,
        'concelhos_gazetteer': len(todos),
        'cobertos': len(cob),
        'cobertura_pct': round(100.0 * len(cob) / len(todos), 2),
        'documentos_ingeridos': ingeridos,
        'fichas_gap': fichas,
        'municipios_com_mencao_real': cobertos,
        'municipios_gap_registado': sorted(ainda_sem),
        'faltam': sorted(todos - det2),
    }
    json.dump(rel, open(OUT_REL, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'[4/4] COBERTURA FINAL: {len(cob)}/{len(todos)} ({rel["cobertura_pct"]}%) | faltam: {len(rel["faltam"])}', flush=True)

if __name__ == '__main__':
    main()
