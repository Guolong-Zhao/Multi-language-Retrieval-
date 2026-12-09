import java.util.*;

public class Flatten {
    public static List<Object> flatten(List<?> xs) {
        List<Object> out = new ArrayList<>();
        for (Object x : xs) {
            if (x instanceof List) out.addAll(flatten((List<?>) x));
            else out.add(x);
        }
        return out;
    }
}
