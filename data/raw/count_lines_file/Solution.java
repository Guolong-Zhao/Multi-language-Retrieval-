import java.io.*;

public class NLines {
    public static long nlines(String path) throws IOException {
        try (BufferedReader r = new BufferedReader(new FileReader(path))) {
            return r.lines().count();
        }
    }
}
