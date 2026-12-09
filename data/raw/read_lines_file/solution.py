def load(path):
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()
