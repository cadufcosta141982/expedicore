import xml.etree.ElementTree as ET
from pathlib import Path

from services.config_store import UNIDADES


def _local_name(tag: str) -> str:
    return tag.split("}")[-1] if "}" in tag else tag


def _find_all_by_local_name(root: ET.Element, name: str) -> list[ET.Element]:
    return [el for el in root.iter() if _local_name(el.tag) == name]


def _text(element: ET.Element | None, default: str = "") -> str:
    if element is None or element.text is None:
        return default
    return element.text.strip()


def _child_by_local_name(parent: ET.Element, name: str) -> ET.Element | None:
    for child in parent:
        if _local_name(child.tag) == name:
            return child
    return None


def _to_float(value: str) -> float:
    try:
        return float(str(value).replace(",", "."))
    except (ValueError, TypeError):
        return 0.0


def build_db_maps(produtos: list[dict]) -> dict[str, dict]:
    maps: dict[str, dict] = {}
    for produto in produtos:
        codigo = produto.get("codigo", "")
        if codigo:
            maps[codigo] = {
                "descricao": produto.get("descricao", ""),
                "sigla": produto.get("sigla", ""),
            }
    return maps


def _parse_item(det: ET.Element, db_maps: dict[str, dict]) -> dict | None:
    prod = _child_by_local_name(det, "prod")
    if prod is None:
        return None

    codigo = _text(_child_by_local_name(prod, "cProd"))
    descricao_xml = _text(_child_by_local_name(prod, "xProd"))
    quantidade = _text(_child_by_local_name(prod, "qCom"), "0")
    unidade_xml = _text(_child_by_local_name(prod, "uCom"))
    valor_produto = _to_float(_text(_child_by_local_name(prod, "vProd"), "0"))

    if not codigo:
        return None

    db_item = db_maps.get(codigo, {})
    descricao = db_item.get("descricao") or descricao_xml
    sigla = db_item.get("sigla", "")

    try:
        qtd_float = float(quantidade.replace(",", "."))
        qtd_fmt = f"{qtd_float:g}"
    except ValueError:
        qtd_fmt = quantidade

    return {
        "codigo": codigo,
        "sigla": sigla,
        "descricao": descricao,
        "quantidade": qtd_fmt,
        "quantidade_num": _to_float(qtd_fmt),
        "unidade_xml": unidade_xml,
        "valor_produto": valor_produto,
    }


def _extract_nota_totais(root: ET.Element, itens: list[dict]) -> tuple[float, float]:
    valor_total = 0.0
    pesos_brutos: list[float] = []
    pesos_liquidos: list[float] = []

    for el in root.iter():
        tag = _local_name(el.tag)
        if tag == "vNF" and not valor_total:
            valor_total = _to_float(_text(el))
        elif tag == "pesoB":
            pesos_brutos.append(_to_float(_text(el)))
        elif tag == "pesoL":
            pesos_liquidos.append(_to_float(_text(el)))

    if not valor_total:
        valor_total = sum(item.get("valor_produto", 0) for item in itens)

    # Peso bruto e peso liquido representam o mesmo volume de duas maneiras
    # diferentes. Somar os dois duplica o peso da nota. Usa-se o bruto quando
    # informado e, como alternativa, o liquido.
    peso_total = sum(pesos_brutos) if any(pesos_brutos) else sum(pesos_liquidos)
    return valor_total, peso_total


def parse_nfe_xml(path: str, db_maps: dict[str, dict] | None = None) -> dict:
    db_maps = db_maps or {}
    tree = ET.parse(path)
    root = tree.getroot()

    numero = ""
    data = ""
    chave_acesso = ""
    for el in root.iter():
        tag = _local_name(el.tag)
        if tag == "nNF" and not numero:
            numero = _text(el)
        if tag == "dhEmi" and not data:
            data = _text(el)[:10]
        if tag == "dEmi" and not data:
            data = _text(el)
        if tag == "chNFe" and not chave_acesso:
            chave_acesso = _text(el)

    if not chave_acesso:
        for el in root.iter():
            if _local_name(el.tag) == "infNFe":
                chave_acesso = el.attrib.get("Id", "").removeprefix("NFe")
                if chave_acesso:
                    break

    itens = []
    for det in _find_all_by_local_name(root, "det"):
        item = _parse_item(det, db_maps)
        if item:
            itens.append(item)

    if not itens:
        raise ValueError(f"Nenhum item encontrado no XML: {Path(path).name}")

    valor_total, peso_total = _extract_nota_totais(root, itens)

    return {
        "arquivo": Path(path).name,
        "caminho_origem": str(Path(path).resolve()),
        "chave_acesso": chave_acesso,
        "numero_nf": numero,
        "data_nf": data,
        "valor_total": valor_total,
        "peso_total": peso_total,
        "itens": itens,
    }


def parse_multiple_xml(
    paths: list[str], db_maps: dict[str, dict] | None = None
) -> tuple[list[dict], list[dict]]:
    notas: list[dict] = []
    erros: list[dict] = []
    for path in paths:
        try:
            notas.append(parse_nfe_xml(path, db_maps))
        except Exception as exc:
            erros.append({"arquivo": Path(path).name, "erro": str(exc)})
    return notas, erros


def aggregate_items(notas: list[dict], unidade: str) -> list[dict]:
    aggregated: dict[str, dict] = {}
    for nota in notas:
        for item in nota["itens"]:
            codigo = item["codigo"]
            if codigo not in aggregated:
                aggregated[codigo] = {
                    "codigo": codigo,
                    "sigla": item.get("sigla", ""),
                    "descricao": item["descricao"],
                    "quantidade": 0.0,
                    "unidade": unidade,
                }
            if not aggregated[codigo]["sigla"] and item.get("sigla"):
                aggregated[codigo]["sigla"] = item["sigla"]
            try:
                aggregated[codigo]["quantidade"] += float(item["quantidade"])
            except ValueError:
                aggregated[codigo]["quantidade"] = item["quantidade"]

    result = []
    for item in aggregated.values():
        qtd = item["quantidade"]
        if isinstance(qtd, float):
            item["quantidade"] = f"{qtd:g}"
        item["quantidade_display"] = f"{item['quantidade']} {item['unidade'].lower()}"
        result.append(item)
    return sorted(result, key=lambda x: x["descricao"].lower())
