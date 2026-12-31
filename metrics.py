from __future__ import annotations

import re
import unicodedata

import pandas as pd


def _normalize_text(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", value.strip().lower())


def filter_category(data: pd.DataFrame, category: str | None = None) -> pd.DataFrame:
    if category and _normalize_text(category) not in {"todas", "todos", "all"}:
        target = _normalize_text(category)
        mask = data["category"].astype(str).map(_normalize_text) == target
        return data[mask].copy()
    return data.copy()


def completed_items(data: pd.DataFrame, category: str | None = None) -> pd.DataFrame:
    filtered = filter_category(data, category)
    return filtered[filtered["status"] == "concluido"].copy()


def _order_status_table(data: pd.DataFrame) -> pd.DataFrame:
    """Consolida status por pedido para evitar contar pedidos com vários itens."""
    if data.empty:
        return pd.DataFrame(columns=["order_id", "status"])

    def choose_status(values: pd.Series) -> str:
        counts = values.value_counts()
        # Em caso de status divergentes para o mesmo pedido, prioriza cancelamento.
        if "cancelado" in counts.index:
            return "cancelado"
        if "concluido" in counts.index:
            return "concluido"
        return str(counts.index[0])

    return data.groupby("order_id", as_index=False).agg(status=("status", choose_status))


def calculate_total_revenue(data: pd.DataFrame, category: str | None = None) -> float:
    return float(completed_items(data, category)["receita"].sum())


def calculate_completed_orders(data: pd.DataFrame, category: str | None = None) -> int:
    items = completed_items(data, category)
    return int(items["order_id"].nunique())


def calculate_average_ticket(data: pd.DataFrame, category: str | None = None) -> float:
    revenue = calculate_total_revenue(data, category)
    orders = calculate_completed_orders(data, category)
    return float(revenue / orders) if orders else 0.0


def calculate_unique_customers(data: pd.DataFrame, category: str | None = None) -> int:
    items = completed_items(data, category)
    known = items[items["customer_id"] != "cliente_nao_informado"]
    return int(known["customer_id"].nunique())


def calculate_cancellation_rate(data: pd.DataFrame, category: str | None = None) -> float:
    """Pedidos cancelados / todos os pedidos distintos, em percentual."""
    filtered = filter_category(data, category)
    order_status = _order_status_table(filtered)
    total_orders = len(order_status)
    if total_orders == 0:
        return 0.0
    cancelled = int((order_status["status"] == "cancelado").sum())
    return float(cancelled / total_orders * 100)


def calculate_monthly_revenue(data: pd.DataFrame, category: str | None = None) -> pd.DataFrame:
    items = completed_items(data, category)
    if items.empty:
        return pd.DataFrame(columns=["mes", "receita"])
    result = (
        items.assign(mes=items["date"].dt.to_period("M").dt.to_timestamp())
        .groupby("mes", as_index=False)["receita"]
        .sum()
        .sort_values("mes")
    )
    return result


def calculate_top_cities(data: pd.DataFrame, category: str | None = None, limit: int = 5) -> pd.DataFrame:
    items = completed_items(data, category)
    if items.empty or "city" not in items.columns:
        return pd.DataFrame(columns=["city", "receita"])
    result = (
        items.groupby("city", as_index=False)["receita"]
        .sum()
        .sort_values("receita", ascending=False)
        .head(max(1, min(int(limit), 20)))
    )
    return result


def get_sales_summary(data: pd.DataFrame, category: str | None = None) -> dict:
    return {
        "categoria": category or "Todas",
        "receita_total": calculate_total_revenue(data, category),
        "pedidos_concluidos": calculate_completed_orders(data, category),
        "ticket_medio": calculate_average_ticket(data, category),
        "clientes_unicos": calculate_unique_customers(data, category),
        "taxa_cancelamento_percentual": calculate_cancellation_rate(data, category),
    }
