def patch_toText(self, patches):
  text = []
  for patch in patches:
    text.append(str(patch))
  return "".join(text)
