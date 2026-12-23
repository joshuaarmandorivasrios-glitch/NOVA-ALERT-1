function normalizeText(value) {
  return value.normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
}
function uniqueStrings(values, label) {
  if (!Array.isArray(values) || !values.length ||
      values.some(value => typeof value !== 'string' || !value.trim()) ||
      new Set(values).size !== values.length) {
    throw new TypeError(label + ' debe contener textos no vacíos y únicos.');
  }
}
function validateCases(cases, count, label, { allowPunctuationOnly = false } = {}) {
  if (!Array.isArray(cases) || !cases.length || count !== cases.length) {
    throw new Error('Cantidad de casos ' + label + ' inválida.');
  }
  const ids = new Set(), texts = new Set();
  for (const item of cases) {
    if (!item || typeof item !== 'object' || Array.isArray(item) ||
        typeof item.id !== 'string' || !item.id.trim() ||
        typeof item.text !== 'string' || !item.text.trim() ||
        (!allowPunctuationOnly && !normalizeText(item.text))) {
      throw new Error('Caso ' + label + ' incompleto o inválido.');
    }
    const normalized = normalizeText(item.text);
    const key = normalized || (allowPunctuationOnly ? 'raw:' + item.text.trim() : '');
    if (ids.has(item.id)) throw new Error('ID ' + label + ' duplicado: ' + item.id);
    if (texts.has(key)) throw new Error('Texto ' + label + ' vacío o duplicado: ' + item.id);
    ids.add(item.id); texts.add(key);
  }
}
function validateOODDataset(dataset) {
  if (!dataset || typeof dataset !== 'object' || Array.isArray(dataset) ||
      dataset.purpose !== 'ood_evaluation_only') {
    throw new Error('El archivo no está marcado como evaluación OOD.');
  }
  // OOD incluye ruido real como entradas compuestas solo por símbolos; deben poder evaluarse.
  validateCases(dataset.cases, dataset.count, 'OOD', { allowPunctuationOnly: true });
  uniqueStrings(dataset.categories, 'Las categorías OOD');
  const categories = new Set(dataset.categories);
  for (const item of dataset.cases) {
    if (item.expected !== 'abstain' || typeof item.category !== 'string' ||
        !categories.has(item.category)) {
      throw new Error('Caso OOD con expectativa o categoría inválida: ' + item.id);
    }
  }
  return dataset;
}
function validateGeneralizationDataset(dataset, modelIntents) {
  if (!dataset || typeof dataset !== 'object' || Array.isArray(dataset) ||
      dataset.purpose !== 'independent_valid_generalization_evaluation') {
    throw new Error('El archivo no está marcado como benchmark de generalización.');
  }
  if (dataset.split !== 'heldout_test') throw new Error('La partición de generalización debe ser heldout_test.');
  validateCases(dataset.cases, dataset.count, 'de generalización');
  uniqueStrings(dataset.intents, 'Las intenciones de generalización');
  if (dataset.cases.length !== dataset.intents.length) {
    throw new Error('El piloto debe contener exactamente un caso por intención.');
  }
  if (modelIntents !== undefined) {
    uniqueStrings(modelIntents, 'Las intenciones del modelo');
    const modelSet = new Set(modelIntents);
    for (const intent of dataset.intents) {
      if (!modelSet.has(intent)) throw new Error('La intención del benchmark no existe en el modelo: ' + intent);
    }
  }
  const intentSet = new Set(dataset.intents), counts = new Map(dataset.intents.map(x => [x, 0]));
  for (const item of dataset.cases) {
    if (item.split !== 'test') throw new Error('El caso ' + item.id + ' no está marcado como test.');
    if (typeof item.expected_intent !== 'string' || !intentSet.has(item.expected_intent)) {
      throw new Error('Intención no declarada en el caso: ' + item.id);
    }
    counts.set(item.expected_intent, counts.get(item.expected_intent) + 1);
  }
  for (const [intent, count] of counts) {
    if (count !== 1) throw new Error('Se esperaba exactamente un caso para ' + intent + ', se encontraron ' + count + '.');
  }
  return dataset;
}
module.exports = { normalizeText, validateOODDataset, validateGeneralizationDataset };
