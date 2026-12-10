public static boolean isFullCode(String code) {
  try {
    return new OpenLocationCode(code).isFull();
  } catch (IllegalArgumentException e) {
    return false;
  }
}
