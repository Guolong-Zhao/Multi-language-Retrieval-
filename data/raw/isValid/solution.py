def isValid(code):
    sep = code.find(SEPARATOR_)
    if code.count(SEPARATOR_) > 1:
        return False
    if len(code) == 1:
        return False
    if sep == -1 or sep > SEPARATOR_POSITION_ or sep % 2 == 1:
        return False
    pad = code.find(PADDING_CHARACTER_)
    if pad != -1:
        if sep < SEPARATOR_POSITION_:
            return False
        if pad == 0:
            return False

        rpad = code.rfind(PADDING_CHARACTER_) + 1
        pads = code[pad:rpad]
        if len(pads) % 2 == 1 or pads.count(PADDING_CHARACTER_) != len(pads):
            return False
        if not code.endswith(SEPARATOR_):
            return False
    if len(code) - sep - 1 == 1:
        return False
    sepPad = SEPARATOR_ + PADDING_CHARACTER_
    for ch in code:
        if ch.upper() not in CODE_ALPHABET_ and ch not in sepPad:
            return False
    return True
