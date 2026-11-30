import re
import unittest
from pathlib import Path

from src.components.layered_importer import DEFAULT_SSOT_NLU_ENTITIES, _build_ssot_nlu_doc

_ROOT = Path(__file__).resolve().parents[1]
_SSOT_DIR = _ROOT / "src" / "shared" / "SSOT"
_TOPIC = re.compile(r'\[([^\]]+)\]\{"entity": "topic"')
# Each build layers its locale over en/US.
_BUILDS = {"en": ["en/US"], "cs": ["en/US", "cs/CZ"], "el": ["en/US", "el/GR"]}


def _topic_texts(layers: list) -> set:
    return {text.lower() for layer in layers for path in (_ROOT / "src" / "locales" / layer / "data").rglob("*.yml") for text in _TOPIC.findall(path.read_text(encoding="utf-8"))}


def _ssot_synonyms(locale: str) -> set:
    doc = _build_ssot_nlu_doc(_SSOT_DIR, locale, DEFAULT_SSOT_NLU_ENTITIES)
    return {line[2:].strip().lower() for item in doc["nlu"] if "synonym" in item for line in item["examples"].splitlines() if line.startswith("- ")}


class CatalogueAnnotationTests(unittest.TestCase):
    def test_no_topic_annotation_takes_an_ssot_name(self) -> None:
        # Rasa maps synonyms by text for every entity type: "pohlaví" annotated as topic sex_types
        # replaced its SSOT value SEX_TYPE, so "Ukaž DTN podle pohlaví" lost its grouping.
        for locale, layers in _BUILDS.items():
            with self.subTest(locale=locale):
                self.assertEqual(sorted(_topic_texts(layers) & _ssot_synonyms(locale)), [])
