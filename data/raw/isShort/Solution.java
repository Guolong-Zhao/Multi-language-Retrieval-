public static boolean isShortCode(String code) {
  try {
    return new OpenLocationCode(code).isShort();
  } catch (IllegalArgumentException e) {
    return false;
  }
}
