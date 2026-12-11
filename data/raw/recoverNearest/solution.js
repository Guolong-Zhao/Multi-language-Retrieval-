OpenLocationCode.recoverNearest = function(
    shortCode, referenceLatitude, referenceLongitude) {
  if (!isShort(shortCode)) {
    if (isFull(shortCode)) {
      return shortCode.toUpperCase();
    } else {
      throw new Error(
          'ValueError: Passed short code is not valid: ' + shortCode);
    }
  }
  referenceLatitude = Number(referenceLatitude);
  referenceLongitude = Number(referenceLongitude);
  if (isNaN(referenceLatitude) || isNaN(referenceLongitude)) {
    throw new Error('ValueError: Reference position are not numbers');
  }
  referenceLatitude = clipLatitude(referenceLatitude);
  referenceLongitude = normalizeLongitude(referenceLongitude);

  shortCode = shortCode.toUpperCase();
  var paddingLength = SEPARATOR_POSITION_ - shortCode.indexOf(SEPARATOR_);
  var resolution = Math.pow(20, 2 - (paddingLength / 2));
  var halfResolution = resolution / 2.0;

  var codeArea = decode(
      encode(referenceLatitude, referenceLongitude).substr(0, paddingLength)
      + shortCode);
  if (referenceLatitude + halfResolution < codeArea.latitudeCenter &&
      codeArea.latitudeCenter - resolution >= -LATITUDE_MAX_) {
    codeArea.latitudeCenter -= resolution;
  } else if (referenceLatitude - halfResolution > codeArea.latitudeCenter &&
             codeArea.latitudeCenter + resolution <= LATITUDE_MAX_) {
    codeArea.latitudeCenter += resolution;
  }

  if (referenceLongitude + halfResolution < codeArea.longitudeCenter) {
    codeArea.longitudeCenter -= resolution;
  } else if (referenceLongitude - halfResolution > codeArea.longitudeCenter) {
    codeArea.longitudeCenter += resolution;
  }

  return encode(
      codeArea.latitudeCenter, codeArea.longitudeCenter, codeArea.codeLength);
};
