public class CountV {
    public static int countV(String text) {
        int n = 0;
        for (char c : text.toLowerCase().toCharArray())
            if ("aeiou".indexOf(c) >= 0) n++;
        return n;
    }
}
