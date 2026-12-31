from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.data import RAW_FILE, prepare_sales_data, read_raw_sales, save_clean_sales


def main() -> None:
    raw = read_raw_sales(RAW_FILE)
    clean_data = prepare_sales_data(raw)
    output = save_clean_sales(clean_data)
    print(f"Arquivo tratado salvo em: {output}")
    print("Separador: ponto e vírgula (;). Decimal: vírgula (,).")
    print(f"Registros tratados: {len(clean_data)}")
    print(f"Datas inválidas preservadas: {int(clean_data['date'].isna().sum())}")


if __name__ == "__main__":
    main()
