public class Ext {
    public static String ext(String path) {
        String name = path.substring(Math.max(path.lastIndexOf('/'), path.lastIndexOf('\\')) + 1);
        int i = name.lastIndexOf('.');
        return i <= 0 ? "" : name.substring(i);
    }
}
