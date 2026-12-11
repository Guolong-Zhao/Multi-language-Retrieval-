public String diff_text1(List<Diff> diffs) {
  StringBuilder text = new StringBuilder();
  for (Diff aDiff : diffs) {
    if (aDiff.operation != Operation.INSERT) {
      text.append(aDiff.text);
    }
  }
  return text.toString();
}
