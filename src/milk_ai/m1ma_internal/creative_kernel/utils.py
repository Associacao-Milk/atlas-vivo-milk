from __future__ import annotations
import hashlib,re,unicodedata
from collections import Counter
WORD_RE=re.compile(r"[A-Za-zÀ-ÿ0-9][A-Za-zÀ-ÿ0-9_\-']{1,}")
SENSITIVE_MARKERS={"race","racial","ethnicity","ethnic","religion","religious","sexual_orientation","gender_identity","health","disability","neurodivergence","political_opinion","trade_union"}
def norm(text):
    text=unicodedata.normalize("NFKD",text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))
def tokens(text): return [norm(x) for x in WORD_RE.findall(text)]
def fingerprint(text): return hashlib.sha256(text.encode("utf-8")).hexdigest()
def lexical_signature(text,topn=12):
    stop={"para","como","uma","uns","umas","que","com","sem","por","dos","das","de","do","da","em","no","na","nos","nas","e","ou","o","a","os","as","um","ao","aos","se","ser","esta","este","isto","isso","mais","menos","the","and","with","from"}
    c=Counter(t for t in tokens(text) if len(t)>=3 and t not in stop)
    return [w for w,_ in c.most_common(topn)]
