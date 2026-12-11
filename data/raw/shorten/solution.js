OpenLocationCode.shorten = function(
    code, latitude, longitude) {
  if (!isFull(code)) {
    throw new Error('ValueError: Passed code is not valid and full: ' + code);
  }
  if (code.indexOf(PADDING_CHARACTER_) != -1) {
    throw new Error('ValueError: Cannot shorten padded codes: ' + code);
  }
  code = code.toUpperCase();
  var codeArea = decode(code);
  if (codeArea.codeLength < MIN_TRIMMABLE_CODE_LEN_) {
    throw new Error(
        'ValueError: Code length must be at least ' +
        MIN_TRIMMABLE_CODE_LEN_);
  }
  latitude = Number(latitude);
  longitude = Number(longitude);
  if (isNaN(latitude) || isNaN(longitude)) {
    throw new Error('ValueError: Reference position are not numbers');
  }
  latitude = clipLatitude(latitude);
  longitude = normalizeLongitude(longitude);
  var range = Math.max(
      Math.abs(codeArea.latitudeCenter - latitude),
      Math.abs(codeArea.longitudeCenter - longitude));
  for (var i = PAIR_RESOLUTIONS_.length - 2; i >= 1; i--) {
    if (range < (PAIR_RESOLUTIONS_[i] * 0.3)) {
      return code.substring((i + 1) * 2);
    }
  }
  return code;
};
