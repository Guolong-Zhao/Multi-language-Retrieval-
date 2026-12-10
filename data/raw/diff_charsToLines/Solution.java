protected void diff_charsToLines(List<Diff> diffs,
                                List<String> lineArray) {
  StringBuilder text;
  for (Diff diff : diffs) {
    text = new StringBuilder();
    for (int j = 0; j < diff.text.length(); j++) {
      text.append(lineArray.get(diff.text.charAt(j)));
    }
    diff.text = text.toString();
  }
}
