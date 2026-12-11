public Object[] patch_apply(LinkedList<Patch> patches, String text) {
  if (patches.isEmpty()) {
    return new Object[]{text, new boolean[0]};
  }

  patches = patch_deepCopy(patches);

  String nullPadding = patch_addPadding(patches);
  text = nullPadding + text + nullPadding;
  patch_splitMax(patches);

  int x = 0;
  int delta = 0;
  boolean[] results = new boolean[patches.size()];
  for (Patch aPatch : patches) {
    int expected_loc = aPatch.start2 + delta;
    String text1 = diff_text1(aPatch.diffs);
    int start_loc;
    int end_loc = -1;
    if (text1.length() > this.Match_MaxBits) {
      start_loc = match_main(text,
          text1.substring(0, this.Match_MaxBits), expected_loc);
      if (start_loc != -1) {
        end_loc = match_main(text,
            text1.substring(text1.length() - this.Match_MaxBits),
            expected_loc + text1.length() - this.Match_MaxBits);
        if (end_loc == -1 || start_loc >= end_loc) {
          start_loc = -1;
        }
      }
    } else {
      start_loc = match_main(text, text1, expected_loc);
    }
    if (start_loc == -1) {
      results[x] = false;
      delta -= aPatch.length2 - aPatch.length1;
    } else {
      results[x] = true;
      delta = start_loc - expected_loc;
      String text2;
      if (end_loc == -1) {
        text2 = text.substring(start_loc,
            Math.min(start_loc + text1.length(), text.length()));
      } else {
        text2 = text.substring(start_loc,
            Math.min(end_loc + this.Match_MaxBits, text.length()));
      }
      if (text1.equals(text2)) {
        text = text.substring(0, start_loc) + diff_text2(aPatch.diffs)
            + text.substring(start_loc + text1.length());
      } else {
        LinkedList<Diff> diffs = diff_main(text1, text2, false);
        if (text1.length() > this.Match_MaxBits
            && diff_levenshtein(diffs) / (float) text1.length()
            > this.Patch_DeleteThreshold) {
          results[x] = false;
        } else {
          diff_cleanupSemanticLossless(diffs);
          int index1 = 0;
          for (Diff aDiff : aPatch.diffs) {
            if (aDiff.operation != Operation.EQUAL) {
              int index2 = diff_xIndex(diffs, index1);
              if (aDiff.operation == Operation.INSERT) {
                text = text.substring(0, start_loc + index2) + aDiff.text
                    + text.substring(start_loc + index2);
              } else if (aDiff.operation == Operation.DELETE) {
                text = text.substring(0, start_loc + index2)
                    + text.substring(start_loc + diff_xIndex(diffs,
                    index1 + aDiff.text.length()));
              }
            }
            if (aDiff.operation != Operation.DELETE) {
              index1 += aDiff.text.length();
            }
          }
        }
      }
    }
    x++;
  }
  text = text.substring(nullPadding.length(), text.length()
      - nullPadding.length());
  return new Object[]{text, results};
}
