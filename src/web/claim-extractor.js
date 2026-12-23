'use strict';

const { canonicalUrl } = require('./evidence-engine');

const MAX_TEXT_CHARS = 20_000;
const MAX_SENTENCES = 100;
const MAX_SENTENCE_CHARS = 500;

const VERBS = [
  'es', 'son', 'era', 'eran', 'fue', 'fueron',
  'está', 'están', 'estaba', 'estaban',
  'tiene', 'tienen', 'tenía', 'tenían',
  'nació', 'nacieron', 'murió', 'murieron',
  'fundó', 'fundaron', 'creó', 'crearon',
  'ocurrió', 'ocurrieron', 'incluye', 'incluyen',
  'contiene', 'contienen', 'produce', 'producen',
  'causa', 'causan', 'significa', 'significan'
];

const OPINION_PREFIX = /^(?:(?:yo)\s+)?(?:creo|pienso|opino|considero)\s+que\s+|^me\s+parece\s+que\s+/i;
const REPORTED_PREFIX = /^según\s+([^,]{2,100}),\s*/i;
const TEMPORAL_PATTERN = /\b(?:hoy|ayer|mañana|actualmente|recientemente|antes|después|desde\s+\d{4}|en\s+\d{4}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2}|\d{1,2}\s+de\s+(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+de\s+\d{4})\b/gi;

function clean(value, max = MAX_SENTENCE_CHARS) {
  return typeof value === 'string'
    ? value.normalize('NFKC').replace(/\s+/g, ' ').trim().slice(0, max)
    : '';
}

function splitSentences(text) {
  return clean(text, MAX_TEXT_CHARS).match(/[^.!?]+[.!?]?/g)?.map(part => part.trim()).filter(Boolean) || [];
}

function parseProposition(sentence) {
  const verbs = VERBS.join('|');
  const pattern = new RegExp(
    '^(.{2,120}?)\\s+(?:(no|nunca|jamás)\\s+)?(' + verbs + ')\\s+(.{1,220})$',
    'i'
  );
  const match = sentence.match(pattern);
  if (!match) return null;
  const subject = clean(match[1], 120).replace(/^[,;:]+|[,;:]+$/g, '').trim();
  const negation = clean(match[2], 20).toLocaleLowerCase('es') || null;
  const predicate = clean(match[3], 40).toLocaleLowerCase('es');
  const value = clean(match[4], 220).replace(/[.!?]+$/, '').trim();
  if (!subject || !predicate || !value) return null;
  return {
    subject,
    predicate,
    value,
    polarity: negation ? 'negative' : 'positive',
    negation
  };
}

function extractClaims(text, provenance = {}) {
  if (typeof text !== 'string') throw new TypeError('El texto fuente debe ser una cadena.');
  const boundedText = text.slice(0, MAX_TEXT_CHARS);
  const truncated = text.length > MAX_TEXT_CHARS;
  const sentences = splitSentences(boundedText);
  const considered = sentences.slice(0, MAX_SENTENCES);
  const claims = [];
  const unparsedSentences = [];

  for (let index = 0; index < considered.length; index++) {
    const original = clean(considered[index], MAX_SENTENCE_CHARS);
    if (!original) continue;
    if (original.startsWith('¿') || original.startsWith('¡') || /[?!]$/.test(original)) {
      unparsedSentences.push({ sentence: original, reason: 'question_or_exclamation_not_parsed_as_assertion' });
      continue;
    }
    let candidate = original;
    let claimType = 'assertion';
    let attribution = null;

    const opinion = candidate.match(OPINION_PREFIX);
    if (opinion) {
      claimType = 'opinion';
      candidate = candidate.slice(opinion[0].length).trim();
    }

    const reported = candidate.match(REPORTED_PREFIX);
    if (reported) {
      attribution = clean(reported[1], 100);
      candidate = candidate.slice(reported[0].length).trim();
    }

    const parsed = parseProposition(candidate);
    if (!parsed) {
      unparsedSentences.push({ sentence: original, reason: 'unsupported_or_ambiguous_structure' });
      continue;
    }

    const temporalMarkers = [...new Set(candidate.match(TEMPORAL_PATTERN) || [])];
    claims.push({
      claimId: `claim-${index + 1}`,
      ...parsed,
      claimType,
      attribution,
      temporalMarkers,
      sentence: original,
      evidenceId: clean(provenance.evidenceId, 100) || null,
      sourceUrl: canonicalUrl(provenance.sourceUrl),
      extractionMethod: 'spanish_pattern_v1',
      reviewRequired: true,
      trust: 'untrusted_external_content'
    });
  }

  return {
    claims,
    unparsedSentences,
    stats: {
      inputChars: text.length,
      analyzedChars: boundedText.length,
      sentenceCount: sentences.length,
      analyzedSentences: considered.length,
      extractedClaims: claims.length,
      unparsedSentences: unparsedSentences.length,
      truncated
    },
    limitations: [
      'La extracción usa patrones superficiales en español; no comprende el significado como un modelo lingüístico.',
      'Una afirmación extraída no es un hecho verificado.',
      'La negación, atribución y referencia temporal se detectan solo en patrones limitados.',
      'Todas las afirmaciones requieren revisión y conservan la fuente como contenido no confiable.'
    ]
  };
}

module.exports = { extractClaims, splitSentences, parseProposition };
