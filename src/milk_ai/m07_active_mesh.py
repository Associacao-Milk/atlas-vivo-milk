"""MILK M07 — Active Analytic Mesh.

Matriz Multiaxial da Linguagem e do Sensível.
Cada operador = vista parcial, nunca tribunal.

M07_ACTIVE_ANALYTIC_MESH_V2
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field, asdict
from typing import Any

from .m07_visual_perception import M07VisualPerception
from .m07_audio_perception import M07AudioPerception


ACTIVE = "ACTIVE"
NOT_TRIGGERED = "NOT_TRIGGERED"
UNSUPPORTED = "UNSUPPORTED"
RESEARCH_REQUIRED = "RESEARCH_REQUIRED"


@dataclass(frozen=True)
class Operator:
    id: str
    label: str
    modalities: tuple[str, ...]
    needs_research: bool = False


@dataclass
class Facet:
    axis: str
    label: str
    status: str
    observations: list[str] = field(default_factory=list)
    limits: list[str] = field(default_factory=list)
    evidence_refs: list[str] = field(default_factory=list)
    epistemic_state: str = "UNKNOWN"

    def to_dict(self):
        return asdict(self)


@dataclass
class FacetBundle:
    event_id: str
    modalities: list[str]
    facets: list[Facet]
    research_gaps: list[dict[str, Any]]
    contract: dict[str, Any]

    def to_dict(self):
        return {
            "event_id": self.event_id,
            "modalities": self.modalities,
            "facets": [x.to_dict() for x in self.facets],
            "research_gaps": self.research_gaps,
            "contract": self.contract,
        }

    def to_context_dict(self):
        # Contexto compacto:
        # os 31 operadores existem, mas só carregamos
        # facetas informativas para o raciocínio.
        informative = [
            x.to_dict()
            for x in self.facets
            if x.status in {
                ACTIVE,
                RESEARCH_REQUIRED,
            }
        ]

        unsupported = [
            x.axis
            for x in self.facets
            if x.status == UNSUPPORTED
        ]

        return {
            "schema": "milk.m07.facet_context.v2",
            "event_id": self.event_id,
            "operator_count": len(self.facets),
            "all_facets": [x.to_dict() for x in self.facets],
            "detail_preservation": {"all_axes_retained": True, "all_research_gaps_retained": True, "ranking_changed": False, "identity_inference": False},
            "informative_facets": informative,
            "unsupported_axes": unsupported,
            "research_gaps": self.research_gaps,
            "contract": self.contract,
        }


OPS = (
    Operator("fonetica","Fonética",("audio","voice")),
    Operator("fonologia","Fonologia",("audio","voice","transcription")),
    Operator("prosodia","Prosódia",("audio","voice")),
    Operator("morfemica","Morfémica",("text","transcription")),
    Operator("morfologia","Morfologia",("text","transcription","toponym")),
    Operator("lexico","Léxico",("text","transcription","voice")),
    Operator("sintaxe","Sintaxe",("text","transcription")),
    Operator("semantica","Semântica",("text","transcription","multimodal"),True),
    Operator("pragmatica","Pragmática",("text","voice","interaction","ritual")),
    Operator("enunciacao","Enunciação",("text","voice","interaction")),
    Operator("discurso","Análise discursiva",("text","voice","image","interaction")),
    Operator("sociolinguistica","Sociolinguística",("voice","text","interaction","territory"),True),
    Operator("dialectologia","Dialectologia",("voice","text","territory"),True),
    Operator("etnolinguistica","Etnolinguística",("voice","text","ritual","territory"),True),
    Operator("conversacao","Análise da conversação",("audio","video","interaction","transcription")),
    Operator("historia_lingua","História da língua",("text","archive","toponym"),True),
    Operator("etimologia","Etimologia",("text","archive","toponym"),True),
    Operator("estilistica","Estilística",("text","voice")),
    Operator("retorica","Retórica",("text","voice","image","interaction")),
    Operator("semiotica","Semiótica",("image","text","object","gesture","space","sound")),
    Operator("psicolinguistica","Psicolinguística",("text","voice","interaction"),True),
    Operator("linguistica_cognitiva","Linguística cognitiva",("text","gesture","multimodal"),True),
    Operator("frames","Frames",("text","voice","multimodal"),True),
    Operator("blending","Conceptual blending",("text","image","gesture","humor","ritual"),True),
    Operator("metafora","Metáfora",("text","voice","image"),True),
    Operator("intertextualidade","Intertextualidade",("text","audio","image","ritual"),True),
    Operator("narratologia","Narratologia",("text","voice","image","ritual")),
    Operator("onomastica","Onomástica",("text","voice","archive","territory","toponym"),True),
    Operator("toponimia","Toponímia",("text","voice","map","archive","territory","toponym"),True),
    Operator("sensorial","Relações sensoriais",("testimony","audio","image","object","ritual")),
    Operator("multimodal","Relações multimodais",("text","audio","image","video","gesture","object","space")),
)


class M07ActiveMesh:

    marker = "M07_ACTIVE_ANALYTIC_MESH_V2"

    def __init__(self):
        self.operators = {x.id: x for x in OPS}

        # M07_VISUAL_ACTIVE_MESH_V1
        self.visual = M07VisualPerception()

        # M07_AUDIO_ACTIVE_MESH_V1
        self.audio = M07AudioPerception()

    def stats(self):
        return {
            "operators": len(self.operators),
            "no_depth_score": True,
            "automatic_learning": False,
        }

    def analyze_image_path(
        self,
        image_path,
        *,
        caption="",
        metadata=None,
        evidence_refs=None,
    ):
        """Analisa imagem sem reduzir a imagem a uma legenda."""

        metadata = dict(
            metadata or {}
        )

        evidence_refs = list(
            evidence_refs or []
        )

        inspection = self.visual.inspect(
            image_path
        )

        evidence_refs.append(
            inspection["evidence_ref"]
        )

        modalities = ["image"]

        if caption.strip():
            modalities.append("text")

        bundle = self.analyze(
            caption,
            modalities=modalities,
            metadata=metadata,
            evidence_refs=evidence_refs,
        )

        # Asset identity is stable; occurrences also retain their context.
        contextual_event_id = bundle.event_id
        asset_id = "m07img:" + inspection["sha256"][:20]
        bundle.contract["visual_asset_id"] = asset_id
        bundle.contract["visual_source_sha256"] = inspection["sha256"]
        bundle.contract["contextual_occurrence_id"] = contextual_event_id
        bundle.contract["occurrence_identity_preserves_context"] = True
        bundle.event_id = asset_id + ":" + contextual_event_id.split(":", 1)[-1]

        by_axis = {
            facet.axis: facet
            for facet in bundle.facets
        }

        visual_observations = (
            self.visual.observations(
                inspection
            )
        )

        # Semiótica:
        # a imagem é reconhecida como ocorrência sígnica,
        # mas o motor não inventa o que ela "significa".
        semiotic = by_axis["semiotica"]
        semiotic.status = ACTIVE
        semiotic.observations = (
            visual_observations
            + [
                (
                    "imagem tratada como ocorrência sígnica; "
                    "significado cultural permanece aberto"
                )
            ]
        )
        semiotic.evidence_refs = list(
            evidence_refs
        )
        semiotic.epistemic_state = (
            "ANALYSIS_DETECTED"
        )
        semiotic.limits = [
            (
                "observação visual formal; "
                "não constitui interpretação semântica"
            )
        ]

        # Sensorial:
        # utiliza somente grandezas observáveis.
        sensory = by_axis["sensorial"]
        sensory.status = ACTIVE
        sensory.observations = [
            visual_observations[1],
            visual_observations[2],
            visual_observations[3],
            visual_observations[4],
        ]
        sensory.evidence_refs = list(
            evidence_refs
        )
        sensory.epistemic_state = (
            "ANALYSIS_DETECTED"
        )
        sensory.limits = [
            (
                "propriedades formais da imagem; "
                "não inferem experiência da pessoa"
            )
        ]

        # Multimodal só fica ACTIVE quando há
        # pelo menos duas modalidades efetivas.
        multimodal = by_axis["multimodal"]

        if len(modalities) >= 2:
            multimodal.status = ACTIVE
            multimodal.observations = [
                (
                    "relação imagem↔texto disponível "
                    "para investigação sem equivalência "
                    "automática entre legenda e imagem"
                )
            ]
            multimodal.evidence_refs = list(
                evidence_refs
            )
            multimodal.epistemic_state = (
                "ANALYSIS_DETECTED"
            )
            multimodal.limits = [
                (
                    "texto e imagem permanecem "
                    "fontes distintas"
                )
            ]

        bundle.contract[
            "visual_perception_local"
        ] = True

        bundle.contract[
            "image_semantic_autoclaim"
        ] = False

        bundle.contract[
            "image_identity_inference"
        ] = False

        bundle.contract[
            "image_object_recognition"
        ] = False

        bundle.contract[
            "image_source_modified"
        ] = False

        # Mantemos observação técnica separada.
        bundle.contract[
            "visual_observation_schema"
        ] = inspection["schema"]

        return bundle, inspection

    def analyze_audio_path(
        self,
        audio_path,
        *,
        transcript="",
        declared_voice=False,
        metadata=None,
        evidence_refs=None,
    ):
        """Analisa WAV local preservando limites epistemológicos."""

        metadata = dict(
            metadata or {}
        )

        evidence_refs = list(
            evidence_refs or []
        )

        inspection = self.audio.inspect(
            audio_path
        )

        evidence_refs.append(
            inspection["evidence_ref"]
        )

        modalities = ["audio"]

        if declared_voice:
            modalities.append("voice")

        if transcript.strip():
            modalities.append("text")
            modalities.append("transcription")

        bundle = self.analyze(
            transcript,
            modalities=modalities,
            metadata=metadata,
            evidence_refs=evidence_refs,
        )

        # Asset identity is stable; occurrences also retain their context.
        contextual_event_id = bundle.event_id
        asset_id = "m07aud:" + inspection["sha256"][:20]
        bundle.contract["audio_asset_id"] = asset_id
        bundle.contract["audio_source_sha256"] = inspection["sha256"]
        bundle.contract["contextual_occurrence_id"] = contextual_event_id
        bundle.contract["occurrence_identity_preserves_context"] = True
        bundle.event_id = asset_id + ":" + contextual_event_id.split(":", 1)[-1]

        by_axis = {
            facet.axis:
                facet
            for facet in bundle.facets
        }

        activity = inspection[
            "acoustic_activity"
        ]

        # -----------------------------------------------
        # SENSORIAL: áudio como ocorrência acústica.
        # -----------------------------------------------

        sensory = by_axis["sensorial"]

        if activity:
            sensory.status = ACTIVE
            sensory.observations = (
                self.audio.acoustic_observations(
                    inspection
                )
            )
            sensory.evidence_refs = list(
                evidence_refs
            )
            sensory.epistemic_state = (
                "ANALYSIS_DETECTED"
            )
            sensory.limits = [
                (
                    "observação acústica formal; "
                    "não determina significado ou "
                    "experiência da pessoa"
                )
            ]

        # -----------------------------------------------
        # FONÉTICA:
        # só se a fonte for declarada como voz.
        # Mesmo assim NÃO fazemos transcrição fonética.
        # -----------------------------------------------

        phonetic = by_axis["fonetica"]

        if declared_voice and activity:
            phonetic.status = ACTIVE
            phonetic.observations = (
                self.audio.acoustic_observations(
                    inspection
                )
            )
            phonetic.evidence_refs = list(
                evidence_refs
            )
            phonetic.epistemic_state = (
                "ANALYSIS_DETECTED"
            )
            phonetic.limits = [
                (
                    "observáveis acústico-fonéticos; "
                    "não constituem transcrição fonética"
                ),
                (
                    "não inferir identidade, origem, "
                    "género, etnia ou estado emocional"
                ),
            ]

        # -----------------------------------------------
        # PROSÓDIA:
        # dinâmica temporal observável.
        # -----------------------------------------------

        prosody = by_axis["prosodia"]

        if declared_voice and activity:
            prosody.status = ACTIVE
            prosody.observations = (
                self.audio.prosodic_observations(
                    inspection
                )
            )
            prosody.evidence_refs = list(
                evidence_refs
            )
            prosody.epistemic_state = (
                "ANALYSIS_DETECTED"
            )
            prosody.limits = [
                (
                    "descrição acústico-temporal; "
                    "não infere emoção ou intenção"
                ),
                (
                    "periodicidade é candidata acústica, "
                    "não rótulo fonológico"
                ),
            ]

        # -----------------------------------------------
        # MULTIMODAL:
        # áudio + transcrição, sem igualdade entre ambos.
        # -----------------------------------------------

        multimodal = by_axis["multimodal"]

        if transcript.strip():
            multimodal.status = ACTIVE
            multimodal.observations = [
                (
                    "relação áudio↔transcrição disponível "
                    "para investigação; transcrição não "
                    "substitui a ocorrência sonora"
                )
            ]
            multimodal.evidence_refs = list(
                evidence_refs
            )
            multimodal.epistemic_state = (
                "ANALYSIS_DETECTED"
            )
            multimodal.limits = [
                (
                    "áudio e transcrição permanecem "
                    "fontes distintas"
                )
            ]

        bundle.contract[
            "audio_perception_local"
        ] = True

        bundle.contract[
            "speaker_identity_inference"
        ] = False

        bundle.contract[
            "emotion_inference"
        ] = False

        bundle.contract[
            "phonetic_transcription_claim"
        ] = False

        bundle.contract[
            "audio_semantic_autoclaim"
        ] = False

        bundle.contract[
            "audio_source_modified"
        ] = False

        return bundle, inspection

    def analyze(
        self,
        text: str,
        *,
        modalities=None,
        metadata=None,
        evidence_refs=None,
    ):
        metadata = dict(metadata or {})
        evidence_refs = list(evidence_refs or [])
        modalities = sorted({
            str(x).casefold()
            for x in (modalities or ["text"])
        })

        tokens = re.findall(
            r"[^\W_]+(?:['’\-][^\W_]+)*",
            text,
            flags=re.UNICODE,
        )

        sentences = [
            x.strip()
            for x in re.split(r"[.!?]+", text)
            if x.strip()
        ]

        facets = []
        gaps = []

        for op in OPS:

            if not set(modalities).intersection(op.modalities):
                facets.append(Facet(
                    op.id,
                    op.label,
                    UNSUPPORTED,
                    limits=["modalidade necessária não presente"],
                ))
                continue

            observations = []

            if op.id == "morfemica":
                long_words = [x for x in tokens if len(x) >= 12]
                if long_words:
                    observations.append(
                        "formas candidatas a segmentação: "
                        + ", ".join(long_words[:8])
                    )

            elif op.id == "morfologia" and tokens:
                observations.append(
                    f"{len(tokens)} formas disponíveis para análise morfológica"
                )

            elif op.id == "lexico" and tokens:
                observations.append(
                    f"{len(tokens)} tokens; "
                    f"{len(set(x.casefold() for x in tokens))} formas distintas"
                )

            elif op.id == "sintaxe" and sentences:
                observations.append(
                    f"{len(sentences)} unidade(s) frásica(s) observáveis"
                )

            elif op.id == "pragmatica":
                marks = []
                if "?" in text:
                    marks.append("interrogação")
                if "!" in text:
                    marks.append("exclamação")
                if marks:
                    observations.append(
                        "marcadores pragmáticos: " + ", ".join(marks)
                    )

            elif op.id == "enunciacao":
                present = [
                    k for k in ("speaker","recipient","place","time","situation")
                    if metadata.get(k)
                ]
                if present:
                    observations.append(
                        "contexto enunciativo explícito: "
                        + ", ".join(present)
                    )

            elif op.id == "discurso" and text.strip():
                observations.append(
                    "material discursivo presente; interpretação permanece aberta"
                )

            elif op.id == "estilistica":
                freq = {}
                for token in tokens:
                    key = token.casefold()
                    freq[key] = freq.get(key, 0) + 1
                repeated = [
                    k for k,v in freq.items()
                    if v >= 3 and len(k) >= 4
                ]
                if repeated:
                    observations.append(
                        "repetições observáveis: "
                        + ", ".join(repeated[:8])
                    )

            elif op.id == "retorica":
                if "?" in text or "!" in text:
                    observations.append(
                        "marcadores formais permitem investigação retórica"
                    )

            elif op.id == "semiotica" and text.strip():
                observations.append(
                    "texto presente como modalidade sígnica; "
                    "nenhum significado único imposto"
                )

            elif op.id == "narratologia":
                temporal = re.findall(
                    r"\b(?:antes|depois|então|quando|era|foi|será)\b",
                    text,
                    flags=re.IGNORECASE,
                )
                if temporal:
                    observations.append(
                        "marcadores temporais: "
                        + ", ".join(temporal[:8])
                    )

            elif op.id in {"onomastica","toponimia"}:
                vals = [
                    f"{k}={metadata[k]}"
                    for k in ("name","toponym","place","territory")
                    if metadata.get(k)
                ]
                if vals:
                    observations.append(
                        "dados territoriais/onomásticos explícitos: "
                        + "; ".join(vals)
                    )

            if observations:
                facets.append(Facet(
                    op.id,
                    op.label,
                    ACTIVE,
                    observations=observations,
                    limits=[
                        "vista parcial; não constitui interpretação final"
                    ],
                    evidence_refs=evidence_refs,
                    epistemic_state="ANALYSIS_DETECTED",
                ))

            elif op.needs_research:
                facets.append(Facet(
                    op.id,
                    op.label,
                    RESEARCH_REQUIRED,
                    limits=[
                        "requer evidência contextual/metodológica adicional"
                    ],
                    evidence_refs=evidence_refs,
                    epistemic_state="UNKNOWN",
                ))
                gaps.append({
                    "axis": op.id,
                    "missing": "specific contextual evidence",
                })

            else:
                facets.append(Facet(
                    op.id,
                    op.label,
                    NOT_TRIGGERED,
                    limits=[
                        "modalidade compatível, mas sem evidência suficiente"
                    ],
                ))

        raw = (
            text
            + "|"
            + repr(sorted(metadata.items()))
        )

        event_id = "m07:" + hashlib.sha256(
            raw.encode("utf-8")
        ).hexdigest()[:20]

        return FacetBundle(
            event_id=event_id,
            modalities=modalities,
            facets=facets,
            research_gaps=gaps,
            contract={
                "operators_are_partial_views": True,
                "no_axis_is_tribunal": True,
                "source_primary_immutable": True,
                "no_depth_score": True,
                "no_identity_inference": True,
                "no_mental_state_diagnosis": True,
                "unsupported_is_valid": True,
                "contradictions_preserved": True,
                "NOEMA_only": True,
                "automatic_learning": False,
            },
        )
