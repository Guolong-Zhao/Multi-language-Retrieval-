var isFull = OpenLocationCode.isFull = function(code) {
  if (!isValid(code)) {
    return false;
  }
  if (isShort(code)) {
    return false;
  }

  var firstLatValue = CODE_ALPHABET_.indexOf(
      code.charAt(0).toUpperCase()) * ENCODING_BASE_;
  if (firstLatValue >= LATITUDE_MAX_ * 2) {
    return false;
  }
  if (code.length > 1) {
    var firstLngValue = CODE_ALPHABET_.indexOf(
        code.charAt(1).toUpperCase()) * ENCODING_BASE_;
    if (firstLngValue >= LONGITUDE_MAX_ * 2) {
      return false;
    }
  }
  return true;
};
