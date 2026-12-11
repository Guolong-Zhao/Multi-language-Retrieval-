public static String encode(double latitude, double longitude, int codeLength) {
  return new OpenLocationCode(latitude, longitude, codeLength).getCode();
}
