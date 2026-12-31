from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.data import load_sales_data
from src.metrics import (
    calculate_average_ticket,
    calculate_cancellation_rate,
    calculate_completed_orders,
    calculate_monthly_revenue,
    calculate_top_cities,
    calculate_total_revenue,
    calculate_unique_customers,
)


@st.cache_data(show_spinner="Carregando e preparando os dados de vendas...")
def get_data() -> pd.DataFrame:
    return load_sales_data()


def money(value: float) -> str:
    formatted = f"{value:,.2f}"
    formatted = formatted.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def main() -> None:
    st.title("Data Pilot | Painel de vendas")
    st.caption("Indicadores calculados em Python a partir dos pedidos da loja.")

    try:
        data = get_data()
    except Exception as exc:
        st.error(str(exc))
        st.info("Confira se `data/sales.csv` existe e se suas colunas estão descritas no README.")
        st.stop()

    invalid_dates = int(data["date"].isna().sum())
    if invalid_dates:
        st.warning(
            f"{invalid_dates} registro(s) têm data inválida. Eles permanecem nos indicadores gerais "
            "de pedidos e cancelamentos, mas não aparecem no gráfico de receita mensal."
        )

    categories = sorted(data["category"].dropna().astype(str).unique().tolist())
    selected_category = st.selectbox("Filtrar por categoria", ["Todas", *categories])
    category_filter = None if selected_category == "Todas" else selected_category

    revenue = calculate_total_revenue(data, category_filter)
    orders = calculate_completed_orders(data, category_filter)
    ticket = calculate_average_ticket(data, category_filter)
    customers = calculate_unique_customers(data, category_filter)
    cancellation_rate = calculate_cancellation_rate(data, category_filter)

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Receita total", money(revenue))
    col2.metric("Pedidos concluídos", f"{orders:,}".replace(",", "."))
    col3.metric("Ticket médio", money(ticket))
    col4.metric("Clientes únicos", f"{customers:,}".replace(",", "."))
    col5.metric("Taxa de cancelamento", f"{cancellation_rate:.2f}%")

    st.caption(
        "Receita, pedidos, ticket médio e clientes consideram apenas pedidos concluídos. "
        "A taxa de cancelamento considera pedidos cancelados sobre todos os pedidos distintos."
    )

    st.subheader("Receita por mês")
    monthly = calculate_monthly_revenue(data, category_filter)
    if monthly.empty:
        st.info("Não há pedidos concluídos para os filtros selecionados.")
    else:
        fig = px.line(
            monthly,
            x="mes",
            y="receita",
            markers=True,
            labels={"mes": "Mês", "receita": "Receita (R$)"},
            title="Evolução mensal da receita",
        )
        fig.update_layout(hovermode="x unified", yaxis_tickprefix="R$ ", yaxis_tickformat=",.2f")
        st.plotly_chart(fig, use_container_width=True)

    # Melhoria escolhida: gráfico das cinco cidades com maior receita.
    st.subheader("Cinco cidades com maior receita")
    cities = calculate_top_cities(data, category_filter, limit=5)
    if cities.empty or (cities["city"] == "Não informada").all():
        st.info("A base não contém cidades informadas suficientes para este gráfico.")
    else:
        city_fig = px.bar(
            cities.sort_values("receita"),
            x="receita",
            y="city",
            orientation="h",
            labels={"city": "Cidade", "receita": "Receita (R$)"},
        )
        city_fig.update_layout(yaxis_title=None, xaxis_tickprefix="R$ ", xaxis_tickformat=",.2f")
        st.plotly_chart(city_fig, use_container_width=True)

    with st.expander("Visualizar dados tratados"):
        st.dataframe(data, use_container_width=True)
        st.download_button(
            "Baixar dados tratados",
            data=data.to_csv(index=False, sep=";", decimal=",", encoding="utf-8-sig"),
            file_name="sales_clean.csv",
            mime="text/csv",
        )


main()
