from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR =  PROJECT_ROOT / "data"
DATA_DIR_RAW = DATA_DIR / "raw"
DATA_DIR_INT = DATA_DIR / "interim"
DATA_DIR_PRO = DATA_DIR / "processed"

DATA_DIR_MODEL = DATA_DIR_PRO / "model_input"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
