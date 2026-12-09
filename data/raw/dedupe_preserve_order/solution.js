function uniq(items) {
  const seen = new Set();
  return items.filter(x => (seen.has(x) ? false : (seen.add(x), true)));
}
