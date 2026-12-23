'use strict';

const { createWikipediaSearchProvider } = require('./search-provider');
const { createCrossrefSearchProvider } = require('./crossref-provider');
const { createFederatedSearchProvider } = require('./federated-provider');
const { createSourceFetcher } = require('./source-fetcher');
const { createWebBridge } = require('./web-bridge');
const { extractReadableText } = require('./extract-html');
const { extractClaims, splitSentences, parseProposition } = require('./claim-extractor');
const { reconcileClaims, classifyRecency, normalizeTemporalContext } = require('./claim-reconciler');
const { buildAnswerContext } = require('./answer-context');
const { validateGroundedResponse } = require('./response-validator');
const {
  canonicalUrl,
  normalizeEvidence,
  groupSimilarEvidence,
  compareClaims,
  buildEvidenceReport
} = require('./evidence-engine');

function createDefaultSearchProvider(options = {}) {
  const providers = options.providers || [
    createWikipediaSearchProvider(options.wikipedia),
    createCrossrefSearchProvider(options.crossref)
  ];
  return createFederatedSearchProvider(providers, { maxResults: options.maxResults || 10 });
}

function createDefaultWebBridge(options = {}) {
  const provider = options.searchProvider || createDefaultSearchProvider(options.search);
  const fetcher = options.sourceFetcher || createSourceFetcher(options.fetcher);
  return createWebBridge({ searchProvider: provider, sourceFetcher: fetcher, mode: options.mode || 'offline' });
}

module.exports = {
  createDefaultWebBridge,
  createDefaultSearchProvider,
  createWikipediaSearchProvider,
  createCrossrefSearchProvider,
  createFederatedSearchProvider,
  createSourceFetcher,
  createWebBridge,
  extractReadableText,
  canonicalUrl,
  normalizeEvidence,
  groupSimilarEvidence,
  compareClaims,
  buildEvidenceReport,
  extractClaims,
  splitSentences,
  parseProposition,
  reconcileClaims,
  classifyRecency,
  normalizeTemporalContext,
  buildAnswerContext,
  validateGroundedResponse
};
