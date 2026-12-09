import java.util.*;

public class Chunks {
    public static <T> List<List<T>> chunks(List<T> seq, int n) {
        List<List<T>> out = new ArrayList<>();
        for (int i = 0; i < seq.size(); i += n)
            out.add(new ArrayList<>(seq.subList(i, Math.min(i + n, seq.size()))));
        return out;
    }
}
