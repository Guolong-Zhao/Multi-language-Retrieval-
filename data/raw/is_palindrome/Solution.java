public class Check {
    public static boolean check(String s) {
        String t = s.replaceAll("[^A-Za-z0-9]", "").toLowerCase();
        int i = 0, j = t.length() - 1;
        while (i < j) if (t.charAt(i++) != t.charAt(j--)) return false;
        return true;
    }
}
