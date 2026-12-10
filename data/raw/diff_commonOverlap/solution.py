def diff_commonOverlap(self, text1, text2):
  text1_length = len(text1)
  text2_length = len(text2)
  if text1_length == 0 or text2_length == 0:
    return 0
  if text1_length > text2_length:
    text1 = text1[-text2_length:]
  elif text1_length < text2_length:
    text2 = text2[:text1_length]
  text_length = min(text1_length, text2_length)
  if text1 == text2:
    return text_length

  best = 0
  length = 1
  while True:
    pattern = text1[-length:]
    found = text2.find(pattern)
    if found == -1:
      return best
    length += found
    if found == 0 or text1[-length:] == text2[:length]:
      best = length
      length += 1
