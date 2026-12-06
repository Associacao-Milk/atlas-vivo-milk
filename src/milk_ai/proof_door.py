"""Cálculo local e determinístico do recibo da Porta de Prova."""

import hashlib

MAX_SONDA_BYTES = 65_536


def bytes_da_sonda(sonda: str) -> bytes:
    if not isinstance(sonda, str):
        raise ValueError("A sonda deve ser texto.")
    if len(sonda) > MAX_SONDA_BYTES:
        raise ValueError("A sonda excede 65 536 bytes UTF-8.")
    try:
        dados = sonda.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("A sonda tem caracteres inválidos em UTF-8.") from exc
    if len(dados) > MAX_SONDA_BYTES:
        raise ValueError("A sonda excede 65 536 bytes UTF-8.")
    return dados


def recibo(sonda: str) -> dict[str, str]:
    return {
        "eco": sonda,
        "pegada": hashlib.sha256(bytes_da_sonda(sonda)).hexdigest(),
        "porta": "ABERTA",
    }


def verificar_contrato() -> bool:
    """Prova local do eco, da pegada e dos limites de entrada."""
    vetores = (
        ("sabor ao viver", "0b69345f124c8422df22bb7768f4cbda9ed33864298b41ec6efccb9ca10f9093"),
        ("", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    )
    if any(recibo(sonda) != {"eco": sonda, "pegada": esperado, "porta": "ABERTA"}
           for sonda, esperado in vetores):
        return False
    fronteira = "\U0001f33b" * (MAX_SONDA_BYTES // 4)
    if recibo(fronteira)["eco"] != fronteira:
        return False
    for sonda in (fronteira + "x", "\ud800"):
        try:
            recibo(sonda)
        except ValueError:
            continue
        return False
    return True
