function flatten(xs) {
  return xs.reduce((acc, x) => acc.concat(Array.isArray(x) ? flatten(x) : [x]), []);
}
