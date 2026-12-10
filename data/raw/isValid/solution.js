var isValid = OpenLocationCode.isValid = function(code) {
  if (!code || typeof code !== 'string') {
    return false;
  }
  if (code.indexOf(SEPARATOR_) == -1) {
    return false;
  }
  if (code.indexOf(SEPARATOR_) != code.lastIndexOf(SEPARATOR_)) {
    return false;
  }
  if (code.length == 1) {
    return false;
  }
  if (code.indexOf(SEPARATOR_) > SEPARATOR_POSITION_ ||
      code.indexOf(SEPARATOR_) % 2 == 1) {
    return false;
  }
  if (code.indexOf(PADDING_CHARACTER_) > -1) {
    if (code.indexOf(SEPARATOR_) < SEPARATOR_POSITION_) {
      return false;
    }
    if (code.indexOf(PADDING_CHARACTER_) == 0) {
      return false;
    }
    var padMatch = code.match(new RegExp('(' + PADDING_CHARACTER_ + '+)', 'g'));
    if (padMatch.length > 1 || padMatch[0].length % 2 == 1 ||
        padMatch[0].length > SEPARATOR_POSITION_ - 2) {
      return false;
    }
    if (code.charAt(code.length - 1) != SEPARATOR_) {
      return false;
    }
  }
  if (code.length - code.indexOf(SEPARATOR_) - 1 == 1) {
    return false;
  }

  code = code.replace(new RegExp('\\' + SEPARATOR_ + '+'), '')
      .replace(new RegExp(PADDING_CHARACTER_ + '+'), '');
  for (var i = 0, len = code.length; i < len; i++) {
    var character = code.charAt(i).toUpperCase();
    if (character != SEPARATOR_ && CODE_ALPHABET_.indexOf(character) == -1) {
      return false;
    }
  }
  return true;
};
