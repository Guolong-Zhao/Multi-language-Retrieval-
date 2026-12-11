static long[] degreesToIntegers(double latitude, double longitude) {
  long lat = (long) Math.floor(latitude * LAT_INTEGER_MULTIPLIER);
  long lng = (long) Math.floor(longitude * LNG_INTEGER_MULTIPLIER);

  lat += LATITUDE_MAX * LAT_INTEGER_MULTIPLIER;
  if (lat < 0) {
    lat = 0;
  } else if (lat >= 2 * LATITUDE_MAX * LAT_INTEGER_MULTIPLIER) {
    lat = 2 * LATITUDE_MAX * LAT_INTEGER_MULTIPLIER - 1;
  }
  lng += LONGITUDE_MAX * LNG_INTEGER_MULTIPLIER;
  if (lng < 0) {
    lng =
        lng % (2 * LONGITUDE_MAX * LNG_INTEGER_MULTIPLIER)
            + 2 * LONGITUDE_MAX * LNG_INTEGER_MULTIPLIER;
  } else if (lng >= 2 * LONGITUDE_MAX * LNG_INTEGER_MULTIPLIER) {
    lng = lng % (2 * LONGITUDE_MAX * LNG_INTEGER_MULTIPLIER);
  }
  return new long[] {lat, lng};
}
