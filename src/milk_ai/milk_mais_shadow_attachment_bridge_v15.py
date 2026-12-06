from __future__ import annotations

def attach_descriptor(target, target_sha256):
    return {
      "target":target,
      "target_sha256":target_sha256,
      "mode":"EXPLICIT_CALL_SITE_ONLY",
      "persistent_patch":False,
      "monkey_patch":False,
      "global_activation":False,
      "production_authority":False
    }

def restore_descriptor(desc):
    return {
      "target":desc["target"],
      "restored":True,
      "target_sha256_expected":desc["target_sha256"],
      "mutation_performed":False
    }
