import java.nio.file.*;
import java.util.List;

public class Load {
    public static List<String> load(String path) throws java.io.IOException {
        return Files.readAllLines(Paths.get(path));
    }
}
