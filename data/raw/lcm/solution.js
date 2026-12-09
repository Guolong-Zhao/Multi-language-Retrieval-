function l(a, b) {
  const gcd = (x, y) => (y ? gcd(y, x % y) : Math.abs(x));
  return a && b ? Math.abs((a / gcd(a, b)) * b) : 0;
}
