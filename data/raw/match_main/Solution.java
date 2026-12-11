public int match_main(String text, String pattern, int loc) {
  if (text == null || pattern == null) {
    throw new IllegalArgumentException("Null inputs. (match_main)");
  }

  loc = Math.max(0, Math.min(loc, text.length()));
  if (text.equals(pattern)) {
    return 0;
  } else if (text.length() == 0) {
    return -1;
  } else if (loc + pattern.length() <= text.length()
      && text.substring(loc, loc + pattern.length()).equals(pattern)) {
    return loc;
  } else {
    return match_bitap(text, pattern, loc);
  }
}
