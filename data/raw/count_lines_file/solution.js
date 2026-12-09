const fs = require("fs");

function nlines(path) {
  const txt = fs.readFileSync(path, "utf8");
  if (txt === "") return 0;
  return txt.split("\n").length - (txt.endsWith("\n") ? 1 : 0);
}
