import re

import pandas as pd
import pdfplumber


def _normalize_codigo(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    text = str(value).strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text


def _normalize_text(value) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    return str(value).strip()


def _find_columns(df: pd.DataFrame) -> tuple[str, str, str | None]:
    col_map = {str(c).strip().lower(): c for c in df.columns}
    codigo_keys = ["codigo", "código", "cod", "cprod", "sku", "referencia", "referência"]
    descricao_keys = ["descricao", "descrição", "desc", "xprod", "produto", "nome"]
    sigla_keys = ["sigla", "abrev", "abreviacao", "abreviação", "abbrev", "ref_curta"]

    codigo_col = next((col_map[k] for k in codigo_keys if k in col_map), None)
    descricao_col = next((col_map[k] for k in descricao_keys if k in col_map), None)
    sigla_col = next((col_map[k] for k in sigla_keys if k in col_map), None)

    if codigo_col is None and len(df.columns) >= 1:
        codigo_col = df.columns[0]
    if descricao_col is None and len(df.columns) >= 2:
        descricao_col = df.columns[1]
    if sigla_col is None and len(df.columns) >= 3:
        sigla_col = df.columns[2]

    if codigo_col is None or descricao_col is None:
        raise ValueError(
            "Não foi possível identificar as colunas de código e descrição no arquivo."
        )
    return codigo_col, descricao_col, sigla_col


def _dataframe_to_produtos(df: pd.DataFrame) -> list[dict]:
    codigo_col, descricao_col, sigla_col = _find_columns(df)
    produtos = []
    for _, row in df.iterrows():
        codigo = _normalize_codigo(row.get(codigo_col))
        descricao = _normalize_text(row.get(descricao_col))
        sigla = _normalize_text(row.get(sigla_col)) if sigla_col else ""
        if codigo and descricao:
            produtos.append({"codigo": codigo, "descricao": descricao, "sigla": sigla})
    return produtos


def import_excel(path: str) -> list[dict]:
    df = pd.read_excel(path, dtype=str)
    df = df.dropna(how="all")
    produtos = _dataframe_to_produtos(df)
    if not produtos:
        raise ValueError("Nenhum produto válido encontrado no arquivo Excel.")
    return produtos


def _extract_from_pdf_text(text: str) -> list[dict]:
    produtos = []
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    pattern = re.compile(r"^(\S+)\s+(.+)$")
    for line in lines:
        match = pattern.match(line)
        if match:
            codigo, descricao = match.groups()
            if len(codigo) <= 30 and len(descricao) >= 3:
                produtos.append({"codigo": codigo, "descricao": descricao, "sigla": ""})
    return produtos


def import_pdf(path: str) -> list[dict]:
    produtos = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables() or []
            for table in tables:
                if not table or len(table) < 2:
                    continue
                header = [str(c or "").strip().lower() for c in table[0]]
                try:
                    codigo_idx = next(
                        i
                        for i, h in enumerate(header)
                        if any(k in h for k in ["cod", "cód", "sku", "ref"])
                    )
                    desc_idx = next(
                        i
                        for i, h in enumerate(header)
                        if any(k in h for k in ["desc", "prod", "nome"])
                    )
                except StopIteration:
                    codigo_idx, desc_idx = 0, 1

                sigla_idx = None
                for i, h in enumerate(header):
                    if any(k in h for k in ["sigla", "abrev"]):
                        sigla_idx = i
                        break

                for row in table[1:]:
                    if not row or len(row) <= max(codigo_idx, desc_idx):
                        continue
                    codigo = _normalize_codigo(row[codigo_idx])
                    descricao = _normalize_text(row[desc_idx])
                    sigla = ""
                    if sigla_idx is not None and len(row) > sigla_idx:
                        sigla = _normalize_text(row[sigla_idx])
                    if codigo and descricao:
                        produtos.append(
                            {"codigo": codigo, "descricao": descricao, "sigla": sigla}
                        )

            if not produtos:
                text = page.extract_text() or ""
                produtos.extend(_extract_from_pdf_text(text))

    if not produtos:
        raise ValueError("Nenhum produto válido encontrado no arquivo PDF.")
    return produtos


def merge_produtos(existing: list[dict], new_items: list[dict]) -> list[dict]:
    merged = {p["codigo"]: p for p in existing}
    for item in new_items:
        current = merged.get(item["codigo"], {})
        merged[item["codigo"]] = {
            "codigo": item["codigo"],
            "descricao": item.get("descricao") or current.get("descricao", ""),
            "sigla": item.get("sigla") or current.get("sigla", ""),
        }
    return list(merged.values())
