
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
import hashlib, json, shutil, time, uuid

@dataclass
class TrainingRequest:
    request_id: str
    source_model: str
    candidate_model: str
    replay_path: str | None
    experience_path: str | None
    max_epochs: int
    learning_rate: float
    seed: int
    human_approved: bool = False

@dataclass
class TrainingResult:
    request_id: str
    status: str
    candidate_model: str
    candidate_sha256: str | None
    metrics: dict
    proof: dict

def sha256(path: str | Path) -> str:
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1048576),b""):
            h.update(b)
    return h.hexdigest()

class GovernedTrainingAPI:
    """
    Official MILK governed training interface.
    This API NEVER trains the canonical model in-place.
    A real trainer adapter must be explicitly registered.
    """
    def __init__(self, canonical_core: str | Path, adapter=None):
        self.canonical_core=Path(canonical_core)
        self.adapter=adapter
        self.canonical_sha=sha256(self.canonical_core)

    def prepare_candidate(self, target: str | Path) -> str:
        target=Path(target)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(self.canonical_core,target)
        return sha256(target)

    def validate_request(self, req: TrainingRequest) -> dict:
        checks={
            "human_approved": req.human_approved is True,
            "source_is_canonical": Path(req.source_model).resolve()==self.canonical_core.resolve(),
            "candidate_is_distinct": Path(req.candidate_model).resolve()!=self.canonical_core.resolve(),
            "max_epochs_bounded": 1 <= int(req.max_epochs) <= 32,
            "learning_rate_positive": 0.0 < float(req.learning_rate) <= 0.01,
            "canonical_unchanged": sha256(self.canonical_core)==self.canonical_sha,
        }
        return {"passed":all(checks.values()),"checks":checks}

    def run(self, req: TrainingRequest) -> TrainingResult:
        pre=self.validate_request(req)
        if not pre["passed"]:
            return TrainingResult(req.request_id,"BLOCKED",req.candidate_model,None,{},pre)
        if self.adapter is None:
            return TrainingResult(
                req.request_id,
                "BLOCKED_NO_REAL_TRAINER_ADAPTER",
                req.candidate_model,
                sha256(req.candidate_model) if Path(req.candidate_model).exists() else None,
                {},
                {"reason":"REAL_TRAINER_ADAPTER_REQUIRED","preflight":pre}
            )

        core_before=sha256(self.canonical_core)
        t0=time.perf_counter()
        metrics=self.adapter.train_candidate(req)
        elapsed=time.perf_counter()-t0
        core_after=sha256(self.canonical_core)

        if core_before != core_after:
            raise RuntimeError("Canonical core mutation detected")

        return TrainingResult(
            req.request_id,
            "CANDIDATE_TRAINED",
            req.candidate_model,
            sha256(req.candidate_model),
            {"elapsed_s":elapsed, **(metrics or {})},
            {"canonical_core_unchanged":True}
        )
