def patch_apply(self, patches, text):
  if not patches:
    return (text, [])

  patches = self.patch_deepCopy(patches)

  nullPadding = self.patch_addPadding(patches)
  text = nullPadding + text + nullPadding
  self.patch_splitMax(patches)

  delta = 0
  results = []
  for patch in patches:
    expected_loc = patch.start2 + delta
    text1 = self.diff_text1(patch.diffs)
    end_loc = -1
    if len(text1) > self.Match_MaxBits:
      start_loc = self.match_main(text, text1[:self.Match_MaxBits],
                                  expected_loc)
      if start_loc != -1:
        end_loc = self.match_main(text, text1[-self.Match_MaxBits:],
            expected_loc + len(text1) - self.Match_MaxBits)
        if end_loc == -1 or start_loc >= end_loc:
          start_loc = -1
    else:
      start_loc = self.match_main(text, text1, expected_loc)
    if start_loc == -1:
      results.append(False)
      delta -= patch.length2 - patch.length1
    else:
      results.append(True)
      delta = start_loc - expected_loc
      if end_loc == -1:
        text2 = text[start_loc : start_loc + len(text1)]
      else:
        text2 = text[start_loc : end_loc + self.Match_MaxBits]
      if text1 == text2:
        text = (text[:start_loc] + self.diff_text2(patch.diffs) +
                    text[start_loc + len(text1):])
      else:
        diffs = self.diff_main(text1, text2, False)
        if (len(text1) > self.Match_MaxBits and
            self.diff_levenshtein(diffs) / float(len(text1)) >
            self.Patch_DeleteThreshold):
          results[-1] = False
        else:
          self.diff_cleanupSemanticLossless(diffs)
          index1 = 0
          for (op, data) in patch.diffs:
            if op != self.DIFF_EQUAL:
              index2 = self.diff_xIndex(diffs, index1)
            if op == self.DIFF_INSERT:  # Insertion
              text = text[:start_loc + index2] + data + text[start_loc +
                                                             index2:]
            elif op == self.DIFF_DELETE:  # Deletion
              text = text[:start_loc + index2] + text[start_loc +
                  self.diff_xIndex(diffs, index1 + len(data)):]
            if op != self.DIFF_DELETE:
              index1 += len(data)
  text = text[len(nullPadding):-len(nullPadding)]
  return (text, results)
