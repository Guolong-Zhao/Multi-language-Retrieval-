def diff_toDelta(self, diffs):
  text = []
  for (op, data) in diffs:
    if op == self.DIFF_INSERT:
      data = data.encode("utf-8")
      text.append("+" + urllib.parse.quote(data, "!~*'();/?:@&=+$,# "))
    elif op == self.DIFF_DELETE:
      text.append("-%d" % len(data))
    elif op == self.DIFF_EQUAL:
      text.append("=%d" % len(data))
  return "\t".join(text)
