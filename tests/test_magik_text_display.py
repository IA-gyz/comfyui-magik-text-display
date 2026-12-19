"""Tests for comfyui-magik-text-display (MagikTextDisplay).

Run from the workspace root, inside an isolated dev environment (never against
production ComfyUI — see DEV_ENVIRONMENT.md):

    .dev-comfyui/dev-venv/bin/python -m unittest discover -s comfyui-magik-text-display/tests -v

The suite is fully hermetic: it needs no ComfyUI checkout, torch, or network.
The backend module imports nothing at all, so no stubs are required; the pack
is loaded as a package through spec_from_file_location with
submodule_search_locations, mirroring ComfyUI's custom-node loader.

The frontend typography helpers have a parallel hermetic suite:

    node --test comfyui-magik-text-display/tests/

Coverage:
- Registration: package exports (NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS,
  WEB_DIRECTORY, __all__), class identity, js/ layout.
- Schema contract: exact required inputs (text/font/font_size/autofit), types,
  defaults, bounds, forceInput, FONTS list contents and uniqueness.
- Node contract: INPUT_IS_LIST, OUTPUT_IS_LIST, OUTPUT_NODE, RETURN_TYPES/NAMES,
  FUNCTION, CATEGORY.
- display(): pass-through of the input list (newlines, braces, HTML, empty and
  Unicode strings), empty list, single item, tuple input, ui payload mirroring
  the result, input list left unmodified, no display separators added.
- Cross-file consistency: GENERIC_FONTS keys in js/typography.js are a subset
  of the backend FONTS combo (the frontend map only covers selectable entries).
"""

import importlib.util
import os
import re
import sys
import unittest


PKG_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_package():
    """Load the pack as a package, mirroring ComfyUI's custom-node loader."""
    spec = importlib.util.spec_from_file_location(
        "comfyui_magik_text_display",
        os.path.join(PKG_DIR, "__init__.py"),
        submodule_search_locations=[PKG_DIR],
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class RegistrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pkg = _load_package()

    def test_class_mappings(self):
        from comfyui_magik_text_display.magik_text_display import MagikTextDisplay
        self.assertEqual(
            self.pkg.NODE_CLASS_MAPPINGS,
            {"MagikTextDisplay": MagikTextDisplay},
        )

    def test_display_name_mappings(self):
        self.assertEqual(
            self.pkg.NODE_DISPLAY_NAME_MAPPINGS,
            {"MagikTextDisplay": "Magik text Display"},
        )

    def test_web_directory(self):
        self.assertEqual(self.pkg.WEB_DIRECTORY, "./js")

    def test_all_exports(self):
        self.assertEqual(
            sorted(self.pkg.__all__),
            ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS", "WEB_DIRECTORY"],
        )

    def test_js_layout(self):
        js_dir = os.path.join(PKG_DIR, "js")
        self.assertTrue(os.path.isdir(js_dir))
        for name in ("magik_text_display.js", "typography.js"):
            self.assertTrue(
                os.path.isfile(os.path.join(js_dir, name)),
                f"missing js/{name}",
            )


class SchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pkg = _load_package()
        cls.module = sys.modules["comfyui_magik_text_display.magik_text_display"]
        cls.node = pkg.NODE_CLASS_MAPPINGS["MagikTextDisplay"]
        cls.schema = cls.node.INPUT_TYPES()
        cls.required = cls.schema["required"]

    def test_exact_required_inputs(self):
        self.assertEqual(set(self.required), {"text", "font", "font_size", "autofit"})
        self.assertNotIn("optional", self.schema)

    def test_text_input(self):
        kind, options = self.required["text"]
        self.assertEqual(kind, "STRING")
        self.assertTrue(options["forceInput"])

    def test_font_input(self):
        choices, options = self.required["font"]
        self.assertEqual(list(choices), self.module.FONTS)
        self.assertEqual(options["default"], "Sans-serif")
        self.assertEqual(choices[0], "Sans-serif")

    def test_fonts_list(self):
        fonts = self.module.FONTS
        self.assertIsInstance(fonts, list)
        self.assertEqual(len(fonts), 17)
        self.assertTrue(all(isinstance(f, str) and f for f in fonts))
        self.assertEqual(len(set(fonts)), len(fonts), "FONTS must be unique")
        for expected in ("System UI", "Noto Sans", "DejaVu Sans Mono",
                         "Liberation Serif", "Arial", "Georgia", "Verdana",
                         "Courier New"):
            self.assertIn(expected, fonts)

    def test_font_size_input(self):
        kind, options = self.required["font_size"]
        self.assertEqual(kind, "INT")
        self.assertEqual(options["default"], 20)
        self.assertEqual(options["min"], 1)
        self.assertEqual(options["max"], 128)
        self.assertEqual(options["step"], 1)

    def test_autofit_input(self):
        kind, options = self.required["autofit"]
        self.assertEqual(kind, "BOOLEAN")
        self.assertFalse(options["default"])


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pkg = _load_package()
        cls.node = pkg.NODE_CLASS_MAPPINGS["MagikTextDisplay"]

    def test_list_flags(self):
        self.assertTrue(self.node.INPUT_IS_LIST)
        self.assertEqual(self.node.OUTPUT_IS_LIST, (True,))

    def test_output_node(self):
        self.assertTrue(self.node.OUTPUT_NODE)

    def test_return_contract(self):
        self.assertEqual(self.node.RETURN_TYPES, ("STRING",))
        self.assertEqual(self.node.RETURN_NAMES, ("text",))

    def test_function_and_category(self):
        self.assertEqual(self.node.FUNCTION, "display")
        self.assertEqual(self.node.CATEGORY, "Magik/Text")

    def test_description(self):
        self.assertIsInstance(self.node.DESCRIPTION, str)
        self.assertTrue(self.node.DESCRIPTION.strip())


class DisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pkg = _load_package()
        cls.node = pkg.NODE_CLASS_MAPPINGS["MagikTextDisplay"]
        cls.instance = cls.node()

    def _call(self, text):
        return self.instance.display(
            text=text, font=["Sans-serif"], font_size=[20], autofit=[False],
        )

    def test_passthrough_preserves_strings_unchanged(self):
        items = [
            "hello\nworld",
            "literal {braces} and <b>html</b>",
            "",
            "  spaces\tand tabs  ",
            "Ünïcode ✓ 日本語",
        ]
        out = self._call(items)
        self.assertEqual(out["result"], (items,))
        self.assertEqual(out["result"][0], items)
        # The input list must not be modified in place.
        self.assertEqual(items, [
            "hello\nworld",
            "literal {braces} and <b>html</b>",
            "",
            "  spaces\tand tabs  ",
            "Ünïcode ✓ 日本語",
        ])

    def test_ui_payload_mirrors_result(self):
        items = ["a", "b", "c"]
        out = self._call(items)
        self.assertEqual(out["ui"]["text"], items)
        self.assertEqual(out["ui"]["text"], out["result"][0])

    def test_no_display_separators_added(self):
        # Blank-line joining is a frontend-only concern; output strings keep
        # their original content (README: "the display separators are never
        # added to output strings").
        out = self._call(["one", "two"])
        self.assertEqual(out["result"][0], ["one", "two"])
        self.assertNotIn("one\n\ntwo", out["result"][0])

    def test_empty_list(self):
        out = self._call([])
        self.assertEqual(out["result"], ([],))
        self.assertEqual(out["ui"]["text"], [])

    def test_single_item(self):
        out = self._call(["only"])
        self.assertEqual(out["result"], (["only"],))

    def test_accepts_any_iterable(self):
        # ComfyUI always delivers lists under INPUT_IS_LIST; list(text) also
        # tolerates other iterables without altering values.
        out = self._call(("x", "y"))
        self.assertEqual(out["result"], (["x", "y"],))

    def test_large_list(self):
        items = [f"line {i}" for i in range(1000)]
        out = self._call(items)
        self.assertEqual(out["result"], (items,))
        self.assertEqual(len(out["ui"]["text"]), 1000)

    def test_typography_arguments_ignored(self):
        # font/font_size/autofit are frontend-only; the backend must not use
        # them for the output.
        out = self.instance.display(
            text=["same"], font=["Bogus Font"], font_size=[999], autofit=[True],
        )
        self.assertEqual(out["result"], (["same"],))


class FrontendConsistencyTests(unittest.TestCase):
    def test_generic_font_keys_are_selectable(self):
        # js/typography.js maps only generic entries; every key must exist in
        # the backend FONTS combo, otherwise the frontend map would cover a
        # value the user can never select.
        _load_package()  # registers the submodule in sys.modules
        fonts = set(sys.modules["comfyui_magik_text_display.magik_text_display"].FONTS)
        with open(os.path.join(PKG_DIR, "js", "typography.js"), encoding="utf-8") as handle:
            src = handle.read()
        block = src.split("GENERIC_FONTS = {", 1)[1].split("}", 1)[0]
        keys = re.findall(r'"([^"]+)"\s*:', block)
        self.assertTrue(keys, "no GENERIC_FONTS keys found")
        for key in keys:
            self.assertIn(key, fonts, f"GENERIC_FONTS key {key!r} not in FONTS")


if __name__ == "__main__":
    unittest.main()