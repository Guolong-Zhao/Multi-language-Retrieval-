import java.util.*;

public class SortedDistinct {
    public static List<Integer> sortedDistinct(List<Integer> values) {
        return new ArrayList<>(new TreeSet<>(values));
    }
}
