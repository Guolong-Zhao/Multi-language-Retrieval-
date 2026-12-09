const fs = require("fs");

function load(path) {
  return fs.readFileSync(path, "utf8").split(/\r?\n/).filter((l, i, a) => i < a.length - 1 || l !== "");
}
