import re
import unittest
from pathlib import Path

from src.components.layered_importer import DEFAULT_SSOT_NLU_ENTITIES, _build_ssot_nlu_doc
from src.components.ssot_canonicalizer import _load_ssot_index

_ROOT = Path(__file__).resolve().parents[1]
_SSOT_DIR = _ROOT / "src" / "shared" / "SSOT"
_TOPIC = re.compile(r'\[([^\]]+)\]\{"entity": "topic"')
_MARKED = re.compile(r"\[([^\]]+)\]\((\w+)\)")
_CATALOGUES = {"chart_type": "ChartType.yml", "sex": "SexType.yml", "statistical_test_type": "StatisticalTestType.yml", "stroke_type": "StrokeType.yml"}
# Two SSOT stroke types are hemorrhagic, so the word names neither.
_HEMORRHAGIC = re.compile(r"ha?emorrhagic|hemoragick|αιμορραγικ")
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

    def test_every_marked_name_is_in_the_ssot(self) -> None:
        # Names match exactly, so a form SSOT lacks ("sloupcovém", "γυναικών") is dropped or passed on as the raw word.
        indexes = {entity: _load_ssot_index(_SSOT_DIR / file) for entity, file in _CATALOGUES.items()}
        for path in sorted((_ROOT / "src" / "locales").rglob("data/**/*.yml")):
            marked = {(entity, text) for text, entity in _MARKED.findall(path.read_text(encoding="utf-8")) if entity in indexes}
            unknown = sorted((entity, text) for entity, text in marked if indexes[entity].lookup(text) is None and not _HEMORRHAGIC.match(text))
            with self.subTest(file=str(path.relative_to(_ROOT))):
                self.assertEqual(unknown, [])
