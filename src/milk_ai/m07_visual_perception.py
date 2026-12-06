"""MILK M07 — Visual Perception.

Observação formal local de imagens.

NÃO:
- identifica pessoas;
- reconhece identidade;
- diagnostica estado mental;
- atribui significado cultural automaticamente;
- reconhece objetos como facto;
- altera a imagem original.

M07_VISUAL_PERCEPTION_V1
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageFilter, ImageStat


class M07VisualPerception:

    marker = "M07_VISUAL_PERCEPTION_V1"

    MAX_PIXELS = 50_000_000

    def inspect(
        self,
        image_path,
    ):
        path = Path(image_path)

        if not path.exists():
            raise FileNotFoundError(path)

        sha = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

        with Image.open(path) as image:

            width, height = image.size

            pixels = width * height

            if pixels > self.MAX_PIXELS:
                raise ValueError(
                    "Imagem excede limite local "
                    "de segurança de pixels."
                )

            image.load()

            fmt = image.format
            mode = image.mode

            if width > height:
                orientation = "landscape"
            elif height > width:
                orientation = "portrait"
            else:
                orientation = "square"

            aspect_ratio = (
                width / height
                if height
                else None
            )

            gray = image.convert("L")

            stat = ImageStat.Stat(gray)

            luminance_mean = float(
                stat.mean[0]
            )

            contrast_std = float(
                stat.stddev[0]
            )

            entropy = float(
                gray.entropy()
            )

            edges = gray.filter(
                ImageFilter.FIND_EDGES
            )

            edge_stat = ImageStat.Stat(
                edges
            )

            edge_energy = float(
                edge_stat.mean[0]
            )

            exif_count = 0

            try:
                exif_count = len(
                    image.getexif()
                )
            except Exception:
                exif_count = 0

        return {
            "schema":
                "milk.m07.visual_observation.v1",

            "sha256":
                sha,

            "evidence_ref":
                "image:sha256:" + sha,

            "format":
                fmt,

            "mode":
                mode,

            "width":
                width,

            "height":
                height,

            "pixels":
                pixels,

            "orientation":
                orientation,

            "aspect_ratio":
                aspect_ratio,

            "luminance_mean_0_255":
                luminance_mean,

            "contrast_std_0_255":
                contrast_std,

            "entropy_bits":
                entropy,

            "edge_energy_0_255":
                edge_energy,

            "exif_tag_count":
                exif_count,

            "identity_inference":
                False,

            "object_recognition":
                False,

            "semantic_claim":
                False,

            "source_modified":
                False,
        }

    def observations(
        self,
        inspection,
    ):
        return [
            (
                "imagem observada: "
                f"{inspection['width']}×"
                f"{inspection['height']} px, "
                f"{inspection['orientation']}"
            ),
            (
                "luminosidade média formal: "
                f"{inspection['luminance_mean_0_255']:.2f}/255"
            ),
            (
                "contraste formal (desvio-padrão): "
                f"{inspection['contrast_std_0_255']:.2f}"
            ),
            (
                "entropia visual: "
                f"{inspection['entropy_bits']:.3f} bits"
            ),
            (
                "energia estrutural de bordas: "
                f"{inspection['edge_energy_0_255']:.2f}/255"
            ),
        ]
