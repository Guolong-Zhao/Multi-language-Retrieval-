public class L {
    static int gcd(int a, int b) { return b == 0 ? Math.abs(a) : gcd(b, a % b); }
    public static int l(int a, int b) {
        return (a == 0 || b == 0) ? 0 : Math.abs(a / gcd(a, b) * b);
    }
}
