public int diff_xIndex(List<Diff> diffs, int loc) {
  int chars1 = 0;
  int chars2 = 0;
  int last_chars1 = 0;
  int last_chars2 = 0;
  Diff lastDiff = null;
  for (Diff aDiff : diffs) {
    if (aDiff.operation != Operation.INSERT) {
      chars1 += aDiff.text.length();
    }
    if (aDiff.operation != Operation.DELETE) {
      chars2 += aDiff.text.length();
    }
    if (chars1 > loc) {
      lastDiff = aDiff;
      break;
    }
    last_chars1 = chars1;
    last_chars2 = chars2;
  }
  if (lastDiff != null && lastDiff.operation == Operation.DELETE) {
    return last_chars2;
  }
  return last_chars2 + (loc - last_chars1);
}
