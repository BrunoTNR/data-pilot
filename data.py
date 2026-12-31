from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Iterable

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data"
RAW_FILE = DATA_DIR / "sales.csv"
CLEAN_FILE = DATA_DIR / "sales_clean.csv"

# Aceita nomes comuns em português e inglês. Se a planilha da aula usar outros
# nomes, basta acrescentar os aliases correspondentes neste dicionário.
ALIASES = {
    "order_id": ["order_id", "id_pedido", "pedido_id", "codigo_pedido", "invoice_no", "invoice", "id_venda", "venda_id", "id"],
    "date": ["date", "data", "order_date", "data_pedido", "data_venda", "data_compra", "created_at"],
    "status": ["status", "situacao", "estado", "order_status", "status_pedido"],
    "category": ["category", "categoria", "product_category", "categoria_produto", "grupo_produto"],
    "customer_id": ["customer_id", "cliente_id", "id_cliente", "customer", "cliente", "consumidor_id"],
    "quantity": ["quantity", "quantidade", "qty", "qtd", "unidades"],
    "unit_price": ["unit_price", "preco_unitario", "preco", "price", "valor_unitario", "preco_venda"],
    "revenue": ["revenue", "receita", "total_amount", "valor_total", "total_venda", "sales_amount", "subtotal", "total"],
    "city": ["city", "cidade", "municipio", "localidade"],
    "product": ["product", "produto", "item", "nome_produto"],
    "channel": ["channel", "canal", "sales_channel", "canal_venda"],
}

COMPLETED_STATUSES = {
    "completed", "complete", "concluido", "concluida", "finalizado", "finalizada",
    "paid", "pago", "paga", "delivered", "entregue", "approved", "aprovado", "aprovada",
}
CANCELLED_STATUSES = {
    "cancelled", "canceled", "cancelado", "cancelada", "cancel", "anulado", "anulada",
}


def _normalize_name(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")


def _normalize_status(value: object) -> str:
    if pd.isna(value):
        return "desconhecido"
    normalized = _normalize_name(str(value))
    if normalized in COMPLETED_STATUSES:
        return "concluido"
    if normalized in CANCELLED_STATUSES:
        return "cancelado"
    return normalized or "desconhecido"


def _to_number(value: object) -> float:
    """Converte valores numéricos com ponto ou vírgula decimal."""
    if pd.isna(value):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)

    text = str(value).strip().replace("R$", "").replace("$", "").replace(" ", "")
    if not text:
        return 0.0

    # Quando ponto e vírgula coexistem, o último separador é tratado como decimal.
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(".", "").replace(",", ".")

    try:
        return float(text)
    except ValueError:
        return 0.0


def _find_column(columns: Iterable[str], aliases: list[str]) -> str | None:
    normalized = {_normalize_name(col): col for col in columns}
    for alias in aliases:
        if alias in normalized:
            return normalized[alias]
    return None


def read_raw_sales(path: Path = RAW_FILE) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Arquivo não encontrado: {path}. Coloque sua planilha em data/sales.csv."
        )
    # sep=None identifica delimitadores comuns, incluindo vírgula e ponto e vírgula.
    try:
        return pd.read_csv(path, sep=None, engine="python")
    except Exception as exc:
        raise ValueError(f"Não foi possível ler {path.name}: {exc}") from exc


def prepare_sales_data(raw: pd.DataFrame) -> pd.DataFrame:
    """Padroniza as colunas e retorna uma linha por item de pedido."""
    if raw.empty:
        raise ValueError("A planilha de vendas está vazia.")

    raw = raw.drop_duplicates().copy()
    mapping: dict[str, str] = {}
    for canonical, aliases in ALIASES.items():
        original = _find_column(raw.columns, aliases)
        if original is not None:
            mapping[canonical] = original

    required = ["date", "status", "category"]
    missing = [name for name in required if name not in mapping]
    if missing:
        raise ValueError(
            "Não encontrei as colunas obrigatórias: " + ", ".join(missing) + ". "
            "Confira os nomes das colunas em data/sales.csv e os aliases em src/data.py."
        )

    data = pd.DataFrame(index=raw.index)
    if "order_id" in mapping:
        data["order_id"] = raw[mapping["order_id"]].astype("string").fillna("pedido_sem_id")
    else:
        data["order_id"] = [f"pedido_{i}" for i in range(len(raw))]

    date_values = raw[mapping["date"]]
    try:
        # format="mixed" permite combinar datas ISO (YYYY-MM-DD) e brasileiras (DD/MM/YYYY).
        data["date"] = pd.to_datetime(date_values, errors="coerce", format="mixed", dayfirst=True)
    except (TypeError, ValueError):  # Compatibilidade com versões antigas do pandas.
        data["date"] = pd.to_datetime(date_values, errors="coerce", dayfirst=True)
    invalid_dates = int(data["date"].isna().sum())
    # Mantém linhas com data inválida para não perder pedidos cancelados nos indicadores gerais.
    # Essas linhas não entram no gráfico mensal, pois não podem ser associadas a um mês.

    data["status"] = raw[mapping["status"]].map(_normalize_status)
    data["category"] = (
        raw[mapping["category"]].astype("string").fillna("Sem categoria").str.strip()
    )

    if "product" in mapping:
        data["product"] = (
            raw[mapping["product"]].astype("string").fillna("Produto não informado").str.strip()
        )
    else:
        data["product"] = "Produto não informado"

    if "channel" in mapping:
        data["channel"] = (
            raw[mapping["channel"]].astype("string").fillna("Não informado")
            .str.strip().str.replace(r"\s+", " ", regex=True).str.lower()
        )
    else:
        data["channel"] = "Não informado"

    if "customer_id" in mapping:
        data["customer_id"] = (
            raw[mapping["customer_id"]].astype("string").fillna("cliente_nao_informado").str.strip()
        )
    else:
        data["customer_id"] = "cliente_nao_informado"

    if "quantity" in mapping:
        data["quantity"] = raw[mapping["quantity"]].map(_to_number)
    else:
        data["quantity"] = 1.0

    if "revenue" in mapping:
        data["receita"] = raw[mapping["revenue"]].map(_to_number)
    elif "unit_price" in mapping:
        data["unit_price"] = raw[mapping["unit_price"]].map(_to_number)
        data["receita"] = data["quantity"] * data["unit_price"]
    else:
        raise ValueError(
            "Não encontrei uma coluna de receita/valor total ou preço unitário. "
            "Adicione o nome correspondente em ALIASES, em src/data.py."
        )

    if "city" in mapping:
        data["city"] = (
            raw[mapping["city"]].astype("string").fillna("Não informada")
            .str.strip().str.replace(r"\s+", " ", regex=True)
        )
    else:
        data["city"] = "Não informada"

    data["quantity"] = data["quantity"].clip(lower=0)
    if "unit_price" not in data.columns:
        data["unit_price"] = 0.0
    data["receita"] = data["receita"].clip(lower=0)
    data = data.sort_values("date").reset_index(drop=True)
    return data


def save_clean_sales(data: pd.DataFrame, path: Path = CLEAN_FILE) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    export = data.copy()
    export["date"] = export["date"].dt.strftime("%Y-%m-%d")
    export.to_csv(path, sep=";", decimal=",", index=False, encoding="utf-8")
    return path


def load_clean_sales(path: Path = CLEAN_FILE) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Arquivo tratado não encontrado: {path}")
    data = pd.read_csv(path, sep=";", decimal=",", parse_dates=["date"])
    return data


def prepare_and_save(path: Path = RAW_FILE) -> Path:
    raw = read_raw_sales(path)
    clean = prepare_sales_data(raw)
    saved = save_clean_sales(clean)
    return saved


def load_sales_data() -> pd.DataFrame:
    """Lê o arquivo tratado; refaz o tratamento se a origem for mais recente."""
    if not RAW_FILE.exists() and not CLEAN_FILE.exists():
        raise FileNotFoundError("Coloque o arquivo sales.csv dentro da pasta data/.")

    must_prepare = not CLEAN_FILE.exists()
    if RAW_FILE.exists() and CLEAN_FILE.exists():
        must_prepare = RAW_FILE.stat().st_mtime > CLEAN_FILE.stat().st_mtime

    if must_prepare:
        prepare_and_save()
    return load_clean_sales()
