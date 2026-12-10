def diff_charsToLines(self, diffs, lineArray):
  for i in range(len(diffs)):
    text = []
    for char in diffs[i][1]:
      text.append(lineArray[ord(char)])
    diffs[i] = (diffs[i][0], "".join(text))
