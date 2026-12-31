from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Data Pilot | Análise de vendas",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

pages = [
    st.Page(str(ROOT_DIR / "pages" / "dashboard.py"), title="Painel de vendas", icon="📊", default=True),
    st.Page(str(ROOT_DIR / "pages" / "chat.py"), title="Converse com os dados", icon="💬"),
]
selected_page = st.navigation(pages)
selected_page.run()
