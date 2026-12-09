function sortedDistinct(values) {
  return [...new Set(values)].sort((a, b) => a - b);
}
