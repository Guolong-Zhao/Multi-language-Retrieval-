public String diff_text2(List<Diff> diffs) {
  StringBuilder text = new StringBuilder();
  for (Diff aDiff : diffs) {
    if (aDiff.operation != Operation.DELETE) {
      text.append(aDiff.text);
    }
  }
  return text.toString();
}
