'use strict';

// Extractor mínimo sin DOM ni ejecución de scripts. El texto extraído es dato no confiable.
function extractReadableText(input, { maxChars = 20_000 } = {}) {
  const html = String(input ?? '');
  const withoutActive = html
    .replace(/<!--[\s\S]*?-->/g, ' ')
    .replace(/<(script|style|noscript|svg|iframe|form)\b[^>]*>[\s\S]*?<\/\1\s*>/gi, ' ')
    .replace(/<(script|style|noscript|svg|iframe|form)\b[^>]*\/?>/gi, ' ')
    .replace(/<(br|\/p|\/div|\/li|\/h[1-6])\b[^>]*>/gi, '\n')
    .replace(/<[^>]+>/g, ' ');
  const text = withoutActive
    .replace(/&nbsp;|&#160;/gi, ' ')
    .replace(/&amp;/gi, '&')
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/&quot;/gi, '"')
    .replace(/&#39;|&apos;/gi, "'")
    .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(Math.min(0x10ffff, Number(n))))
    .replace(/\s+/g, ' ')
    .trim();
  return text.slice(0, Math.max(0, maxChars));
}

module.exports = { extractReadableText };
