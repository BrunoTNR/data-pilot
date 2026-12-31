from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
load_dotenv(ROOT_DIR / ".env")

from src.agent import ask_data_pilot
from src.data import load_sales_data


@st.cache_data(show_spinner="Carregando os dados de vendas...")
def get_data():
    return load_sales_data()


def main() -> None:
    st.title("Data Pilot | Converse com os dados")
    st.caption("Pergunte sobre as vendas em português. O modelo escolhe uma ferramenta Python para consultar os números.")

    try:
        data = get_data()
    except Exception as exc:
        st.error(str(exc))
        st.stop()

    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    with st.expander("Exemplos de perguntas"):
        st.markdown(
            "- Qual foi a receita total e quantos pedidos foram concluídos?\n"
            "- Qual categoria gerou mais receita por mês?\n"
            "- Quais foram as cinco cidades com maior receita?\n"
            "- Qual é a taxa de cancelamento da categoria Eletrônicos?"
        )

    for message in st.session_state.chat_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("tools_used"):
                st.caption("Ferramenta(s) Python executada(s): " + ", ".join(message["tools_used"]))

    question = st.chat_input("Faça uma pergunta sobre suas vendas...")
    if question:
        st.session_state.chat_messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        history = [
            {"role": item["role"], "content": item["content"]}
            for item in st.session_state.chat_messages[:-1]
            if item["role"] in {"user", "assistant"}
        ]

        with st.chat_message("assistant"):
            with st.spinner("Consultando os dados e preparando a resposta..."):
                try:
                    answer, _, tools_used = ask_data_pilot(question, data, history)
                    st.markdown(answer)
                    if tools_used:
                        st.caption("Ferramenta(s) Python executada(s): " + ", ".join(tools_used))
                    st.session_state.chat_messages.append({
                        "role": "assistant",
                        "content": answer,
                        "tools_used": tools_used,
                    })
                except Exception as exc:
                    st.error(str(exc))
                    st.info(
                        "Confira se o arquivo .env contém uma chave válida do OpenRouter e "
                        "se o modelo configurado oferece suporte a chamadas de ferramentas."
                    )

    if st.session_state.chat_messages and st.button("Limpar conversa"):
        st.session_state.chat_messages = []
        st.rerun()


main()
