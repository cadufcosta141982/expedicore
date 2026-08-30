from services.config_store import UNIDADES
from services.xml_parser import _to_float


UNIT_ALIASES = {
    "CX": "CX",
    "CAIXA": "CX",
    "CAIX": "CX",
    "CXT": "CX",
    "UN": "UND",
    "UND": "UND",
    "UNID": "UND",
    "UNIDADE": "UND",
    "PC": "UND",
    "PÇ": "UND",
    "PT": "PT",
    "PCT": "PT",
    "PACOTE": "PT",
    "PCTO": "PT",
    "L": "L",
    "LT": "L",
    "LITRO": "L",
    "LTS": "L",
    "KG": "KG",
    "KILO": "KG",
    "KILOS": "KG",
    "KGS": "KG",
}


def _normalize_unit(unit: str) -> str:
    key = str(unit or "").strip().upper().replace(".", "")
    return UNIT_ALIASES.get(key, key or "OUTROS")


def _format_money(value: float) -> str:
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _format_weight(value: float) -> str:
    return f"{value:,.3f} kg".replace(",", "X").replace(".", ",").replace("X", ".")


def _format_qty(value: float) -> str:
    if value == int(value):
        return str(int(value))
    return f"{value:g}"


def compute_analytics(notas: list[dict]) -> dict:
    notas_resumo = []
    unidades: dict[str, float] = {u: 0.0 for u in UNIDADES}
    unidades["OUTROS"] = 0.0

    valor_total_geral = 0.0
    peso_total_geral = 0.0

    for nota in notas:
        valor = _to_float(nota.get("valor_total", 0))
        peso = _to_float(nota.get("peso_total", 0))
        valor_total_geral += valor
        peso_total_geral += peso

        notas_resumo.append(
            {
                "arquivo": nota.get("arquivo", ""),
                "numero_nf": nota.get("numero_nf", ""),
                "data_nf": nota.get("data_nf", ""),
                "valor_total": valor,
                "peso_total": peso,
                "qtd_itens": len(nota.get("itens", [])),
                "valor_display": _format_money(valor),
                "peso_display": _format_weight(peso),
            }
        )

        for item in nota.get("itens", []):
            unit = _normalize_unit(item.get("unidade_xml", ""))
            qty = _to_float(item.get("quantidade_num", item.get("quantidade", 0)))
            if unit in unidades:
                unidades[unit] += qty
            else:
                unidades["OUTROS"] += qty

    unidades_display = []
    for unit, qty in unidades.items():
        if qty > 0:
            unidades_display.append(
                {
                    "unidade": unit,
                    "quantidade": qty,
                    "display": f"{_format_qty(qty)} {unit.lower()}",
                }
            )

    return {
        "notas": notas_resumo,
        "valor_total_geral": valor_total_geral,
        "peso_total_geral": peso_total_geral,
        "valor_total_display": _format_money(valor_total_geral),
        "peso_total_display": _format_weight(peso_total_geral),
        "qtd_notas": len(notas),
        "unidades": unidades_display,
    }
