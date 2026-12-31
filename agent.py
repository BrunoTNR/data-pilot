from __future__ import annotations

import json
import os
from typing import Any

import requests

from src.metrics import (
    calculate_monthly_revenue,
    calculate_top_cities,
    get_sales_summary,
)

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "consultar_resumo_vendas",
            "description": (
                "Use para responder perguntas sobre receita total, quantidade de pedidos concluídos, "
                "ticket médio, clientes únicos ou taxa de cancelamento. Informe a categoria quando "
                "o usuário mencionar uma; use 'Todas' quando não houver filtro."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {
                        "type": "string",
                        "description": "Nome exato da categoria ou 'Todas'.",
                    }
                },
                "required": ["categoria"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_receita_mensal",
            "description": (
                "Use para consultar a receita de cada mês e responder perguntas sobre evolução "
                "mensal, mês de maior receita ou comparação entre meses. A receita considera "
                "somente pedidos concluídos."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "categoria": {
                        "type": "string",
                        "description": "Nome exato da categoria ou 'Todas'.",
                    }
                },
                "required": ["categoria"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_top_cidades",
            "description": (
                "Use para descobrir quais cidades geraram mais receita em pedidos concluídos. "
                "É a ferramenta apropriada para perguntas sobre cidades líderes ou ranking geográfico."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "limite": {
                        "type": "integer",
                        "description": "Quantidade de cidades no ranking, entre 1 e 10.",
                    },
                    "categoria": {
                        "type": "string",
                        "description": "Nome exato da categoria ou 'Todas'.",
                    },
                },
                "required": ["limite", "categoria"],
                "additionalProperties": False,
            },
        },
    },
]

SYSTEM_PROMPT = """Você é o Data Pilot, assistente de análise de vendas.
Responda em português brasileiro, com clareza e objetividade.

REGRA PRINCIPAL: o Python calcula e você explica. Nunca invente, estime ou calcule
valores de vendas por conta própria. Para qualquer pergunta que dependa de dados,
use uma das ferramentas disponíveis e responda exclusivamente com base no retorno.
Se faltar uma categoria ou período necessário, peça esclarecimento. Não afirme que
consultou um dado se nenhuma ferramenta foi executada.

As métricas de receita, pedidos, ticket médio e clientes consideram somente pedidos
concluídos. A taxa de cancelamento é calculada como pedidos cancelados divididos
pelo total de pedidos distintos. Informe valores monetários em R$ e percentuais
com duas casas decimais quando fizer sentido. Se o conjunto não tiver dados para
responder, diga isso claramente. Não exponha a chave da API ou detalhes internos.
"""


def _run_tool(name: str, arguments: dict[str, Any], data) -> dict[str, Any]:
    category = arguments.get("categoria") or arguments.get("category") or "Todas"
    if name == "consultar_resumo_vendas":
        return get_sales_summary(data, category)
    if name == "consultar_receita_mensal":
        table = calculate_monthly_revenue(data, category)
        rows = [
            {"mes": row.mes.strftime("%Y-%m"), "receita": round(float(row.receita), 2)}
            for row in table.itertuples(index=False)
        ]
        return {"categoria": category, "receita_mensal": rows}
    if name == "consultar_top_cidades":
        limit = max(1, min(int(arguments.get("limite", 5)), 10))
        table = calculate_top_cities(data, category, limit)
        rows = [
            {"cidade": str(row.city), "receita": round(float(row.receita), 2)}
            for row in table.itertuples(index=False)
        ]
        return {"categoria": category, "limite": limit, "cidades": rows}
    raise ValueError(f"Ferramenta não reconhecida: {name}")


def ask_data_pilot(
    question: str,
    data,
    history: list[dict[str, str]] | None = None,
    max_tool_rounds: int = 4,
) -> tuple[str, list[dict[str, str]], list[str]]:
    """Envia pergunta ao OpenRouter, executa ferramentas Python e devolve a resposta."""
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    model = os.getenv("OPENROUTER_MODEL", "openrouter/free").strip()
    if not api_key or api_key == "cole_sua_chave_aqui":
        raise RuntimeError("Chave OpenRouter ausente. Configure OPENROUTER_API_KEY no arquivo .env.")

    messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    for item in (history or [])[-10:]:
        if item.get("role") in {"user", "assistant"}:
            messages.append({"role": item["role"], "content": item.get("content", "")})
    messages.append({"role": "user", "content": question})

    tools_used: list[str] = []
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/",
        "X-Title": "Data Pilot",
    }

    for _ in range(max_tool_rounds + 1):
        payload = {
            "model": model,
            "messages": messages,
            "tools": TOOLS,
            "tool_choice": "auto",
            "temperature": 0.2,
        }
        try:
            response = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=90)
        except requests.RequestException as exc:
            raise RuntimeError(f"Não foi possível conectar ao OpenRouter: {exc}") from exc

        if response.status_code >= 400:
            detail = response.text[:1000]
            raise RuntimeError(
                f"OpenRouter retornou HTTP {response.status_code}. Verifique sua chave, "
                f"os limites da conta e se o modelo suporta tool calling. Detalhes: {detail}"
            )

        try:
            message = response.json()["choices"][0]["message"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("A resposta do OpenRouter veio em um formato inesperado.") from exc

        tool_calls = message.get("tool_calls") or []
        messages.append(message)

        if not tool_calls:
            answer = message.get("content") or "Não recebi uma resposta textual do modelo."
            return answer, messages, tools_used

        for call in tool_calls:
            function = call.get("function", {})
            tool_name = function.get("name", "")
            raw_arguments = function.get("arguments") or "{}"
            try:
                arguments = json.loads(raw_arguments)
            except json.JSONDecodeError:
                arguments = {}

            try:
                result = _run_tool(tool_name, arguments, data)
                tools_used.append(tool_name)
                tool_content = json.dumps(result, ensure_ascii=False, default=str)
            except Exception as exc:
                tool_content = json.dumps({"erro": str(exc)}, ensure_ascii=False)

            messages.append({
                "role": "tool",
                "tool_call_id": call.get("id", ""),
                "content": tool_content,
            })

    raise RuntimeError("O modelo excedeu o limite de chamadas de ferramentas. Tente reformular a pergunta.")
