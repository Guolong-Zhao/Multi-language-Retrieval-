var isShort = OpenLocationCode.isShort = function(code) {
  if (!isValid(code)) {
    return false;
  }
  if (code.indexOf(SEPARATOR_) >= 0 &&
      code.indexOf(SEPARATOR_) < SEPARATOR_POSITION_) {
    return true;
  }
  return false;
};
