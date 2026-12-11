def diff_xIndex(self, diffs, loc):
  chars1 = 0
  chars2 = 0
  last_chars1 = 0
  last_chars2 = 0
  for x in range(len(diffs)):
    (op, text) = diffs[x]
    if op != self.DIFF_INSERT:  # Equality or deletion.
      chars1 += len(text)
    if op != self.DIFF_DELETE:  # Equality or insertion.
      chars2 += len(text)
    if chars1 > loc:  # Overshot the location.
      break
    last_chars1 = chars1
    last_chars2 = chars2

  if len(diffs) != x and diffs[x][0] == self.DIFF_DELETE:
    return last_chars2
  return last_chars2 + (loc - last_chars1)
