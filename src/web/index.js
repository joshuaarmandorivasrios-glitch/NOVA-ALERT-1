'use strict';

const { createWikipediaSearchProvider } = require('./search-provider');
const { createSourceFetcher } = require('./source-fetcher');
const { createWebBridge } = require('./web-bridge');
const { extractReadableText } = require('./extract-html');

function createDefaultWebBridge(options = {}) {
  const provider = options.searchProvider || createWikipediaSearchProvider(options.search);
  const fetcher = options.sourceFetcher || createSourceFetcher(options.fetcher);
  return createWebBridge({ searchProvider: provider, sourceFetcher: fetcher, mode: options.mode || 'offline' });
}

module.exports = {
  createDefaultWebBridge,
  createWikipediaSearchProvider,
  createSourceFetcher,
  createWebBridge,
  extractReadableText
};
