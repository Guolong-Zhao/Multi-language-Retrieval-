public static boolean isValidCode(String code) {
  if (code == null || code.length() < 2) {
    return false;
  }
  code = code.toUpperCase();

  int separatorPosition = code.indexOf(SEPARATOR);
  if (separatorPosition == -1) {
    return false;
  }
  if (separatorPosition != code.lastIndexOf(SEPARATOR)) {
    return false;
  }
  if (separatorPosition % 2 != 0 || separatorPosition > SEPARATOR_POSITION) {
    return false;
  }

  if (separatorPosition == SEPARATOR_POSITION) {
    if (CODE_ALPHABET.indexOf(code.charAt(0)) > 8) {
      return false;
    }

    if (CODE_ALPHABET.indexOf(code.charAt(1)) > 17) {
      return false;
    }
  }

  boolean paddingStarted = false;
  for (int i = 0; i < separatorPosition; i++) {
    if (CODE_ALPHABET.indexOf(code.charAt(i)) == -1 && code.charAt(i) != PADDING_CHARACTER) {
      return false;
    }
    if (paddingStarted) {
      if (code.charAt(i) != PADDING_CHARACTER) {
        return false;
      }
    } else if (code.charAt(i) == PADDING_CHARACTER) {
      paddingStarted = true;
      if (separatorPosition < SEPARATOR_POSITION) {
        return false;
      }
      if (i != 2 && i != 4 && i != 6) {
        return false;
      }
    }
  }

  if (code.length() > separatorPosition + 1) {
    if (paddingStarted) {
      return false;
    }
    if (code.length() == separatorPosition + 2) {
      return false;
    }
    for (int i = separatorPosition + 1; i < code.length(); i++) {
      if (CODE_ALPHABET.indexOf(code.charAt(i)) == -1) {
        return false;
      }
    }
  }

  return true;
}
