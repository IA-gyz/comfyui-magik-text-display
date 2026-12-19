// Unit tests for the framework-free typography helpers.
// Run with: node --test tests/  (from the pack directory)
//      or:  node --test comfyui-magik-text-display/tests/  (from the workspace root)
import { test } from "node:test";
import assert from "node:assert/strict";
import { GENERIC_FONTS, fontFamilyFor, largestFittingFontSize } from "../js/typography.js";

// Minimal layout model: a box whose scroll size grows linearly with the font
// size applied to it. Only the properties largestFittingFontSize touches are
// modelled (style.fontSize writes, scrollHeight/scrollWidth reads, plus the
// area's client dimensions).
class FakeBox {
    constructor({ heightFactor = 0, widthFactor = 0, clientWidth = 1000, clientHeight = 1000 } = {}) {
        this.style = {};
        this._heightFactor = heightFactor;
        this._widthFactor = widthFactor;
        this.clientWidth = clientWidth;
        this.clientHeight = clientHeight;
    }
    get fontSize() {
        return parseFloat(this.style.fontSize);
    }
    get scrollHeight() {
        return this.fontSize * this._heightFactor;
    }
    get scrollWidth() {
        return this.fontSize * this._widthFactor;
    }
}

test("generic fonts map directly", () => {
    assert.equal(fontFamilyFor("Sans-serif"), "sans-serif");
    assert.equal(fontFamilyFor("Serif"), "serif");
    assert.equal(fontFamilyFor("Monospace"), "monospace");
    assert.equal(fontFamilyFor("System UI"), "system-ui, sans-serif");
    for (const [key, value] of Object.entries(GENERIC_FONTS)) {
        assert.equal(fontFamilyFor(key), value);
    }
});

test("named monospace fonts get a monospace fallback", () => {
    assert.equal(fontFamilyFor("Courier New"), '"Courier New", monospace');
    assert.equal(fontFamilyFor("Noto Sans Mono"), '"Noto Sans Mono", monospace');
    assert.equal(fontFamilyFor("DejaVu Sans Mono"), '"DejaVu Sans Mono", monospace');
});

test("named serif fonts get a serif fallback", () => {
    assert.equal(fontFamilyFor("Georgia"), '"Georgia", serif');
    assert.equal(fontFamilyFor("Noto Serif"), '"Noto Serif", serif');
    assert.equal(fontFamilyFor("Liberation Serif"), '"Liberation Serif", serif');
});

test("other named fonts fall back to sans-serif", () => {
    assert.equal(fontFamilyFor("Arial"), '"Arial", sans-serif');
    assert.equal(fontFamilyFor("Verdana"), '"Verdana", sans-serif');
    assert.equal(fontFamilyFor("Noto Sans"), '"Noto Sans", sans-serif');
    assert.equal(fontFamilyFor("DejaVu Sans"), '"DejaVu Sans", sans-serif');
    assert.equal(fontFamilyFor("Liberation Sans"), '"Liberation Sans", sans-serif');
});

test("named fonts are quoted in the CSS value", () => {
    const value = fontFamilyFor("Some Fancy Font");
    assert.match(value, /^"Some Fancy Font", (monospace|serif|sans-serif)$/);
});

test("prototype-like names do not leak Object.prototype values", () => {
    // Object.hasOwn guard: only real generic entries map directly.
    assert.equal(fontFamilyFor("toString"), '"toString", sans-serif');
    assert.equal(fontFamilyFor("constructor"), '"constructor", sans-serif');
});

test("autofit finds the largest size fitting both dimensions", () => {
    // Content grows 2px tall and 3px wide per font-size unit; the 100x100
    // area is width-bound: 3*33 = 99 fits, 3*34 = 102 overflows.
    const content = new FakeBox({ heightFactor: 2, widthFactor: 3 });
    const area = new FakeBox({ clientWidth: 100, clientHeight: 100 });
    assert.equal(largestFittingFontSize(content, area), 33);
    assert.equal(content.style.fontSize, "33px");
});

test("autofit respects an exact boundary fit", () => {
    // 2*64 = 128 fits exactly (<=), 2*65 = 130 overflows.
    const content = new FakeBox({ heightFactor: 2, widthFactor: 0 });
    const area = new FakeBox({ clientWidth: 1000, clientHeight: 128 });
    assert.equal(largestFittingFontSize(content, area), 64);
});

test("autofit caps at 128 when everything fits", () => {
    const content = new FakeBox({ heightFactor: 1, widthFactor: 1 });
    const area = new FakeBox({ clientWidth: 10000, clientHeight: 10000 });
    assert.equal(largestFittingFontSize(content, area), 128);
    assert.equal(content.style.fontSize, "128px");
});

test("autofit floors at 1 when even 1 px overflows", () => {
    const content = new FakeBox({ heightFactor: 1, widthFactor: 0 });
    const area = new FakeBox({ clientWidth: 1000, clientHeight: 0 });
    assert.equal(largestFittingFontSize(content, area), 1);
    assert.equal(content.style.fontSize, "1px");
});

test("autofit always returns a whole pixel size in 1..128", () => {
    const cases = [
        { heightFactor: 0, widthFactor: 0, clientWidth: 1, clientHeight: 1 },
        { heightFactor: 7, widthFactor: 13, clientWidth: 37, clientHeight: 91 },
        { heightFactor: 1, widthFactor: 1, clientWidth: 128, clientHeight: 128 },
        { heightFactor: 255, widthFactor: 1, clientWidth: 1000, clientHeight: 1000 },
    ];
    for (const box of cases) {
        const content = new FakeBox(box);
        const area = new FakeBox(box);
        const size = largestFittingFontSize(content, area);
        assert.ok(Number.isInteger(size), `size ${size} is not an integer`);
        assert.ok(size >= 1 && size <= 128, `size ${size} out of range`);
        assert.equal(content.style.fontSize, `${size}px`);
    }
});

test("autofit does not mutate the area", () => {
    const content = new FakeBox({ heightFactor: 2, widthFactor: 3 });
    const area = new FakeBox({ clientWidth: 100, clientHeight: 100 });
    const before = { ...area };
    largestFittingFontSize(content, area);
    assert.deepEqual({ ...area }, before);
    assert.deepEqual(area.style, {});
});