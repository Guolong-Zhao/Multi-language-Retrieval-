def nlines(path):
    n = 0
    with open(path, "rb") as f:
        for _ in f:
            n += 1
    return n
