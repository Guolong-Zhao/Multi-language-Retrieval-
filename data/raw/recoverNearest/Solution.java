public OpenLocationCode recover(double referenceLatitude, double referenceLongitude) {
  if (isFull()) {
    return this;
  }
  referenceLatitude = clipLatitude(referenceLatitude);
  referenceLongitude = normalizeLongitude(referenceLongitude);

  int digitsToRecover = SEPARATOR_POSITION - code.indexOf(SEPARATOR);
  double prefixPrecision = Math.pow(ENCODING_BASE, 2 - (digitsToRecover / 2));

  String recoveredPrefix =
      new OpenLocationCode(referenceLatitude, referenceLongitude)
          .getCode()
          .substring(0, digitsToRecover);
  OpenLocationCode recovered = new OpenLocationCode(recoveredPrefix + code);
  CodeArea recoveredCodeArea = recovered.decode();
  double recoveredLatitude = recoveredCodeArea.getCenterLatitude();
  double recoveredLongitude = recoveredCodeArea.getCenterLongitude();

  double latitudeDiff = recoveredLatitude - referenceLatitude;
  if (latitudeDiff > prefixPrecision / 2 && recoveredLatitude - prefixPrecision > -LATITUDE_MAX) {
    recoveredLatitude -= prefixPrecision;
  } else if (latitudeDiff < -prefixPrecision / 2
      && recoveredLatitude + prefixPrecision < LATITUDE_MAX) {
    recoveredLatitude += prefixPrecision;
  }

  double longitudeDiff = recoveredCodeArea.getCenterLongitude() - referenceLongitude;
  if (longitudeDiff > prefixPrecision / 2) {
    recoveredLongitude -= prefixPrecision;
  } else if (longitudeDiff < -prefixPrecision / 2) {
    recoveredLongitude += prefixPrecision;
  }

  return new OpenLocationCode(
      recoveredLatitude, recoveredLongitude, recovered.getCode().length() - 1);
}
