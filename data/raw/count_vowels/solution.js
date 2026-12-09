function countV(text) {
  return (text.toLowerCase().match(/[aeiou]/g) || []).length;
}
