import java.util.*;

public class Uniq {
    public static <T> List<T> uniq(List<T> items) {
        return new ArrayList<>(new LinkedHashSet<>(items));
    }
}
