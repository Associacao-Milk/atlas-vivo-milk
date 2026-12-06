from .utils import lexical_signature
def multiple_listenings(content,self_asserted):
    sig=lexical_signature(content,10)
    return {"reduced":[f"forma/sinal: {x}" for x in sig[:5]],"causal":["fontes e condições materiais ainda por investigar"],"semantic":["sentidos permanecem plurais até haver evidência/contexto"],"dialogical":["procurar confirmação, contradição, margem, leitura local e silêncio"],"identity":(["usar apenas atributos identitários auto-declarados: "+", ".join(sorted(self_asserted))] if self_asserted else ["nenhuma identidade sensível inferida"])}
