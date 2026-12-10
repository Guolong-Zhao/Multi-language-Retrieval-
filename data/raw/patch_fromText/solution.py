def patch_fromText(self, textline):
  patches = []
  if not textline:
    return patches
  text = textline.split('\n')
  while len(text) != 0:
    m = re.match(r"^@@ -(\d+),?(\d*) \+(\d+),?(\d*) @@$", text[0])
    if not m:
      raise ValueError("Invalid patch string: " + text[0])
    patch = patch_obj()
    patches.append(patch)
    patch.start1 = int(m.group(1))
    if m.group(2) == '':
      patch.start1 -= 1
      patch.length1 = 1
    elif m.group(2) == '0':
      patch.length1 = 0
    else:
      patch.start1 -= 1
      patch.length1 = int(m.group(2))

    patch.start2 = int(m.group(3))
    if m.group(4) == '':
      patch.start2 -= 1
      patch.length2 = 1
    elif m.group(4) == '0':
      patch.length2 = 0
    else:
      patch.start2 -= 1
      patch.length2 = int(m.group(4))

    del text[0]

    while len(text) != 0:
      if text[0]:
        sign = text[0][0]
      else:
        sign = ''
      line = urllib.parse.unquote(text[0][1:])
      if sign == '+':
        patch.diffs.append((self.DIFF_INSERT, line))
      elif sign == '-':
        patch.diffs.append((self.DIFF_DELETE, line))
      elif sign == ' ':
        patch.diffs.append((self.DIFF_EQUAL, line))
      elif sign == '@':
        break
      elif sign == '':
        pass
      else:
        raise ValueError("Invalid patch mode: '%s'\n%s" % (sign, line))
      del text[0]
  return patches
