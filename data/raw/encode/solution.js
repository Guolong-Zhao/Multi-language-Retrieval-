var encode = OpenLocationCode.encode = function(latitude,
    longitude, codeLength) {
  latitude = Number(latitude);
  longitude = Number(longitude);

  const locationIntegers = locationToIntegers(latitude, longitude);

  return encodeIntegers(locationIntegers[0], locationIntegers[1], codeLength);
};
