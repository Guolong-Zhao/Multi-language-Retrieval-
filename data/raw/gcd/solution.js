function g(a, b) {
  while (b) [a, b] = [b, a % b];
  return Math.abs(a);
}
