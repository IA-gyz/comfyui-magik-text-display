// typography.js
// Framework-free typography helpers for Magik Text Display.
// Kept separate from the ComfyUI extension registration so they can be
// unit-tested with plain Node (node --test) without a browser.

export const GENERIC_FONTS = {
    "Sans-serif": "sans-serif",
    "Serif": "serif",
    "Monospace": "monospace",
    "System UI": "system-ui, sans-serif",
};

/**
 * CSS font-family value for a font selector entry.
 *
 * Generic fonts map directly; named fonts are quoted and get a heuristic
 * generic fallback (monospace / serif / sans-serif) so the browser always
 * has a matching family when the named font is not installed.
 *
 * @param {string} font entry name from the backend FONTS combo
 * @returns {string} CSS font-family value
 */
export function fontFamilyFor(font) {
    if (Object.hasOwn(GENERIC_FONTS, font)) return GENERIC_FONTS[font];
    const fallback = /Mono|Courier/.test(font) ? "monospace"
        : /Serif|Georgia/.test(font) ? "serif"
        : "sans-serif";
    return `"${font}", ${fallback}`;
}

/**
 * Binary-search the largest whole-pixel font size (1-128 px) whose content
 * fits inside area in both dimensions, then apply it.
 *
 * @param {{style: object, scrollHeight: number, scrollWidth: number}} content
 *   element whose style.fontSize is probed and finally set to the result
 * @param {{clientWidth: number, clientHeight: number}} area
 *   available box (the content element itself when self-fitting)
 * @returns {number} the largest fitting size, or 1 when even 1 px overflows
 */
export function largestFittingFontSize(content, area) {
    // Find the largest whole-pixel size that fits both dimensions.
    let low = 1;
    let high = 128;
    let best = 1;
    while (low <= high) {
        const size = Math.floor((low + high) / 2);
        content.style.fontSize = `${size}px`;
        if (content.scrollHeight <= area.clientHeight && content.scrollWidth <= area.clientWidth) {
            best = size;
            low = size + 1;
        } else {
            high = size - 1;
        }
    }
    content.style.fontSize = `${best}px`;
    return best;
}