public int diff_levenshtein(List<Diff> diffs) {
  int levenshtein = 0;
  int insertions = 0;
  int deletions = 0;
  for (Diff aDiff : diffs) {
    switch (aDiff.operation) {
    case INSERT:
      insertions += aDiff.text.length();
      break;
    case DELETE:
      deletions += aDiff.text.length();
      break;
    case EQUAL:
      levenshtein += Math.max(insertions, deletions);
      insertions = 0;
      deletions = 0;
      break;
    }
  }
  levenshtein += Math.max(insertions, deletions);
  return levenshtein;
}
