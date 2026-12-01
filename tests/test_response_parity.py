import glob
import unittest

import yaml

_LOCALES = ("en/US", "cs/CZ", "el/GR")
# The catalog each guided question's answers come from.
_GUIDED_CATALOGS = {"group_by": "GroupByType.yml", "sex": "SexType.yml", "stroke_type": "StrokeType.yml", "chart_type": "ChartType.yml"}


def _responses(locale: str) -> dict:
    out: dict = {}
    for path in glob.glob(f"src/locales/{locale}/domain/**/*.yml", recursive=True):
        with open(path, encoding="utf-8") as handle:
            out.update((yaml.safe_load(handle) or {}).get("responses") or {})
    return out


def _buttons(variants: list) -> list:
    return [button for variant in variants for button in variant.get("buttons") or []]


def _ssot_names(filename: str) -> set:
    with open(f"src/shared/SSOT/{filename}", encoding="utf-8") as handle:
        items = yaml.safe_load(handle)
    return {str(name).lower() for item in items for name in [item["canonical"], *(n for names in (item.get("synonyms") or {}).values() for n in names or [])]}


class ResponseParityTests(unittest.TestCase):
    def test_every_english_response_is_written_in_czech_and_greek_with_its_buttons(self) -> None:
        # A response a locale lacks falls back to the English layer under it.
        english = _responses("en/US")
        for locale in ("cs/CZ", "el/GR"):
            with self.subTest(locale=locale):
                responses = _responses(locale)
                self.assertEqual(sorted(set(english) - set(responses)), [])
                for name, variants in english.items():
                    self.assertEqual(len(_buttons(responses[name])), len(_buttons(variants)), name)

    def test_a_guided_answer_button_sends_an_ssot_name(self) -> None:
        for locale in _LOCALES:
            responses = _responses(locale)
            for slot, filename in _GUIDED_CATALOGS.items():
                names = _ssot_names(filename)
                for button in _buttons(responses.get(f"utter_ask_guided_visualization_form_{slot}", [])):
                    payload = str(button["payload"])
                    if not payload.startswith("/"):
                        self.assertIn(payload.lower(), names, f"{locale} {slot}")
