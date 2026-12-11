def match_main(self, text, pattern, loc):
  if text == None or pattern == None:
    raise ValueError("Null inputs. (match_main)")

  loc = max(0, min(loc, len(text)))
  if text == pattern:
    return 0
  elif not text:
    return -1
  elif text[loc:loc + len(pattern)] == pattern:
    return loc
  else:
    match = self.match_bitap(text, pattern, loc)
    return match
