from pathlib import Path

train = Path("codesearch/train.py")
cli = Path("scripts/train.py")

def replace_once(src, old, new):
    assert src.count(old) == 1, repr(old)
    return src.replace(old, new, 1)

src = train.read_text()
src = replace_once(src,
    'def train(cfg: TrainConfig, processed_dir="data/processed"):',
    'def train(cfg: TrainConfig, processed_dir="data/processed", validation_dir=None):')
src = replace_once(src, '    ds = Dataset(processed_dir)\n', 
    '    ds = Dataset(processed_dir)\n    validation_ds = Dataset(validation_dir) if validation_dir is not None else ds\n')
src = replace_once(src, '        s = evaluate(r, ds, "val", cfg.pool)["summary"]["mixed"]',
    '        s = evaluate(r, validation_ds, "val", cfg.pool)["summary"]["mixed"]')
train.write_text(src)
src = cli.read_text()
src = replace_once(src, 'a = vars(ap.parse_args())', 
    'ap.add_argument("--validation-data", default=None, help="Frozen validation snapshot for epoch selection")\na = vars(ap.parse_args())')
src = replace_once(src, 'train(TrainConfig(**a), data)', 
    'validation_data = a.pop("validation_data")\ntrain(TrainConfig(**a), data, validation_data)')
cli.write_text(src)
