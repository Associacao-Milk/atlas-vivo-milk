"""MILK M07 — Local Acoustic Perception.

Observação acústica de WAV usando somente numpy/scipy.

NÃO:
- identifica falante;
- infere identidade;
- infere emoção;
- transcreve foneticamente;
- diagnostica estado mental;
- mede significado;
- modifica a fonte.

M07_AUDIO_PERCEPTION_V1
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile


class M07AudioPerception:

    marker = "M07_AUDIO_PERCEPTION_V1"

    MAX_FILE_BYTES = 256 * 1024 * 1024
    MAX_ANALYSIS_SECONDS = 120.0

    def _normalise(self, data):
        arr = np.asarray(data)

        if np.issubdtype(arr.dtype, np.integer):
            info = np.iinfo(arr.dtype)
            scale = float(
                max(
                    abs(int(info.min)),
                    abs(int(info.max)),
                )
            )

            arr = (
                arr.astype(np.float64)
                / max(scale, 1.0)
            )

        else:
            arr = arr.astype(np.float64)

        if arr.ndim == 2:
            channels = arr.shape[1]
            mono = arr.mean(axis=1)
        else:
            channels = 1
            mono = arr.reshape(-1)

        mono = np.nan_to_num(
            mono,
            nan=0.0,
            posinf=0.0,
            neginf=0.0,
        )

        return mono, channels

    def _periodicity(self, x, sr):
        if len(x) < int(sr * 0.08):
            return None, 0.0

        # Janela limitada para custo controlado.
        x = x[: int(sr * 10.0)]

        # Redução apenas para cálculo de periodicidade.
        stride = max(
            1,
            int(np.ceil(sr / 16000.0)),
        )

        y = x[::stride]
        ds_sr = sr / stride

        y = y - float(np.mean(y))

        if float(np.sqrt(np.mean(y * y))) < 1e-7:
            return None, 0.0

        ac = signal.correlate(
            y,
            y,
            mode="full",
            method="fft",
        )

        ac = ac[len(y) - 1:]

        if ac[0] <= 0:
            return None, 0.0

        min_lag = max(
            1,
            int(ds_sr / 500.0),
        )

        max_lag = min(
            len(ac) - 1,
            int(ds_sr / 70.0),
        )

        if max_lag <= min_lag:
            return None, 0.0

        region = ac[
            min_lag:max_lag + 1
        ]

        relative_index = int(
            np.argmax(region)
        )

        lag = min_lag + relative_index

        strength = float(
            ac[lag] / ac[0]
        )

        if strength < 0.15:
            return None, strength

        hz = float(
            ds_sr / lag
        )

        return hz, strength

    def inspect(self, audio_path):
        path = Path(audio_path)

        if not path.exists():
            raise FileNotFoundError(path)

        if path.stat().st_size > self.MAX_FILE_BYTES:
            raise ValueError(
                "Áudio excede limite local de segurança."
            )

        raw_hash = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

        sr, data = wavfile.read(path)

        if int(sr) <= 0:
            raise ValueError(
                "Sample rate WAV inválido."
            )

        mono, channels = self._normalise(
            data
        )

        total_samples = len(mono)

        duration = (
            total_samples / float(sr)
            if sr
            else 0.0
        )

        limit = min(
            total_samples,
            int(
                sr
                * self.MAX_ANALYSIS_SECONDS
            ),
        )

        x = mono[:limit]

        if len(x) == 0:
            raise ValueError(
                "WAV sem amostras."
            )

        x = x - float(
            np.mean(x)
        )

        rms = float(
            np.sqrt(
                np.mean(
                    x * x
                )
            )
        )

        peak = float(
            np.max(
                np.abs(x)
            )
        )

        activity = bool(
            rms > 1e-7
            and peak > 1e-6
        )

        if len(x) > 1:
            zcr = float(
                np.mean(
                    np.signbit(x[:-1])
                    != np.signbit(x[1:])
                )
            )
        else:
            zcr = 0.0

        # Espectro.
        n = len(x)

        window = np.hanning(n)

        spectrum = np.abs(
            np.fft.rfft(
                x * window
            )
        )

        frequencies = np.fft.rfftfreq(
            n,
            d=1.0 / float(sr),
        )

        spectral_sum = float(
            np.sum(spectrum)
        )

        if spectral_sum > 0:
            centroid = float(
                np.sum(
                    frequencies
                    * spectrum
                )
                / spectral_sum
            )

            bandwidth = float(
                np.sqrt(
                    np.sum(
                        (
                            frequencies
                            - centroid
                        ) ** 2
                        * spectrum
                    )
                    / spectral_sum
                )
            )

        else:
            centroid = 0.0
            bandwidth = 0.0

        # Envelope temporal.
        frame_length = max(
            1,
            int(sr * 0.025),
        )

        hop = max(
            1,
            int(sr * 0.010),
        )

        frame_rms = []

        for start in range(
            0,
            max(1, len(x) - frame_length + 1),
            hop,
        ):
            frame = x[
                start:start + frame_length
            ]

            if len(frame) == 0:
                continue

            frame_rms.append(
                float(
                    np.sqrt(
                        np.mean(
                            frame * frame
                        )
                    )
                )
            )

        if frame_rms:
            envelope_mean = float(
                np.mean(frame_rms)
            )

            envelope_std = float(
                np.std(frame_rms)
            )

            threshold = max(
                1e-7,
                peak * 0.02,
            )

            silence_ratio = float(
                np.mean(
                    np.asarray(frame_rms)
                    < threshold
                )
            )
        else:
            envelope_mean = rms
            envelope_std = 0.0
            silence_ratio = 0.0

        periodicity_hz, periodicity_strength = (
            self._periodicity(
                x,
                int(sr),
            )
        )

        return {
            "schema":
                "milk.m07.acoustic_observation.v1",

            "sha256":
                raw_hash,

            "evidence_ref":
                "audio:sha256:" + raw_hash,

            "sample_rate_hz":
                int(sr),

            "channels":
                int(channels),

            "duration_seconds":
                float(duration),

            "analysis_seconds":
                float(
                    len(x)
                    / float(sr)
                ),

            "analysis_truncated":
                bool(
                    duration
                    > self.MAX_ANALYSIS_SECONDS
                ),

            "rms":
                rms,

            "peak":
                peak,

            "zero_crossing_rate":
                zcr,

            "spectral_centroid_hz":
                centroid,

            "spectral_bandwidth_hz":
                bandwidth,

            "energy_envelope_mean":
                envelope_mean,

            "energy_envelope_std":
                envelope_std,

            "silence_ratio":
                silence_ratio,

            "periodicity_candidate_hz":
                periodicity_hz,

            "periodicity_strength":
                periodicity_strength,

            "acoustic_activity":
                activity,

            "speaker_identity_inference":
                False,

            "emotion_inference":
                False,

            "phonetic_transcription":
                False,

            "semantic_claim":
                False,

            "source_modified":
                False,
        }

    def acoustic_observations(
        self,
        inspection,
    ):
        output = [
            (
                "duração observada: "
                f"{inspection['duration_seconds']:.3f} s"
            ),
            (
                "taxa de amostragem: "
                f"{inspection['sample_rate_hz']} Hz"
            ),
            (
                "energia RMS: "
                f"{inspection['rms']:.6f}"
            ),
            (
                "taxa de cruzamento por zero: "
                f"{inspection['zero_crossing_rate']:.6f}"
            ),
            (
                "centróide espectral: "
                f"{inspection['spectral_centroid_hz']:.2f} Hz"
            ),
            (
                "largura espectral: "
                f"{inspection['spectral_bandwidth_hz']:.2f} Hz"
            ),
        ]

        if (
            inspection[
                "periodicity_candidate_hz"
            ]
            is not None
        ):
            output.append(
                (
                    "periodicidade acústica candidata: "
                    f"{inspection['periodicity_candidate_hz']:.2f} Hz "
                    "(não constitui identificação fonética)"
                )
            )

        return output

    def prosodic_observations(
        self,
        inspection,
    ):
        return [
            (
                "variação do envelope energético: "
                f"{inspection['energy_envelope_std']:.6f}"
            ),
            (
                "proporção de quadros de baixa energia: "
                f"{inspection['silence_ratio']:.4f}"
            ),
            (
                "força de periodicidade acústica: "
                f"{inspection['periodicity_strength']:.4f}"
            ),
        ]
