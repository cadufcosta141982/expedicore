import xml.etree.ElementTree as ET
import tempfile
from pathlib import Path

from reportlab.graphics.barcode import code128
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from pypdf import PdfReader, PdfWriter


PAGE_WIDTH, _ = A4
MARGIN = 8 * mm
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN
BLACK = colors.HexColor("#202020")
GRAY = colors.HexColor("#f2f2f2")
BLUE = colors.HexColor("#0067c0")


def _name(tag: str) -> str:
    return tag.split("}")[-1] if "}" in tag else tag


def _child(parent: ET.Element | None, name: str) -> ET.Element | None:
    if parent is None:
        return None
    return next((item for item in parent if _name(item.tag) == name), None)


def _first(root: ET.Element | None, name: str) -> ET.Element | None:
    if root is None:
        return None
    return next((item for item in root.iter() if _name(item.tag) == name), None)


def _value(parent: ET.Element | None, name: str, default: str = "") -> str:
    item = _child(parent, name)
    return (item.text or "").strip() if item is not None else default


def _money(value: str) -> str:
    try:
        number = float((value or "0").replace(",", "."))
        return f"{number:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except ValueError:
        return value or "0,00"


def _qty(value: str) -> str:
    try:
        number = float((value or "0").replace(",", "."))
        return f"{number:g}".replace(".", ",")
    except ValueError:
        return value


def _date(value: str) -> str:
    raw = (value or "")[:10]
    parts = raw.split("-")
    return f"{parts[2]}/{parts[1]}/{parts[0]}" if len(parts) == 3 else raw


def _escape(value: str) -> str:
    return str(value or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _styles() -> dict[str, ParagraphStyle]:
    return {
        "tiny": ParagraphStyle("tiny", fontName="Helvetica", fontSize=6.4, leading=8, textColor=BLACK),
        "small": ParagraphStyle("small", fontName="Helvetica", fontSize=7.4, leading=9, textColor=BLACK),
        "small_center": ParagraphStyle("small_center", fontName="Helvetica", fontSize=7.4, leading=9, alignment=TA_CENTER, textColor=BLACK),
        "small_right": ParagraphStyle("small_right", fontName="Helvetica", fontSize=7.4, leading=9, alignment=TA_RIGHT, textColor=BLACK),
        "bold": ParagraphStyle("bold", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=BLACK),
        "title": ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=17, leading=19, alignment=TA_CENTER, textColor=BLACK),
        "section": ParagraphStyle("section", fontName="Helvetica-Bold", fontSize=7.5, leading=9, textColor=BLACK),
    }


def _p(value: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(_escape(value), style)


def _box_label(label: str, value: str, styles: dict, align: str = "left") -> Paragraph:
    style = styles["small_right"] if align == "right" else styles["small"]
    return Paragraph(f"<font size='5.5' color='#666666'>{_escape(label)}</font><br/>{_escape(value or '-')} ", style)


def _party_table(title: str, party: ET.Element | None, styles: dict) -> list:
    address = _child(party, "enderEmit") or _child(party, "enderDest")
    document = _value(party, "CNPJ") or _value(party, "CPF")
    location = " - ".join(filter(None, [_value(address, "xMun"), _value(address, "UF")]))
    street = ", ".join(filter(None, [_value(address, "xLgr"), _value(address, "nro")]))
    street = " - ".join(filter(None, [street, _value(address, "xBairro")]))
    section = Table([[_p(title, styles["section"])]], colWidths=[CONTENT_WIDTH])
    section.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), .6, BLACK), ("LEFTPADDING", (0, 0), (-1, -1), 1), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    data = [
        [_box_label("NOME / RAZAO SOCIAL", _value(party, "xNome"), styles), _box_label("CNPJ / CPF", document, styles), _box_label("INSCRICAO ESTADUAL", _value(party, "IE"), styles)],
        [_box_label("ENDERECO", street, styles), _box_label("MUNICIPIO / UF", location, styles), _box_label("CEP / TELEFONE", " / ".join(filter(None, [_value(address, "CEP"), _value(address, "fone")])), styles)],
    ]
    table = Table(data, colWidths=[CONTENT_WIDTH * .52, CONTENT_WIDTH * .28, CONTENT_WIDTH * .20])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .45, BLACK), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return [section, table]


def gerar_danfe_pdf(xml_path: str, output_path: str) -> str:
    root = ET.parse(xml_path).getroot()
    inf_nfe = _first(root, "infNFe")
    if inf_nfe is None:
        raise ValueError("O arquivo nao contem uma NF-e valida (infNFe nao encontrado).")

    ide = _child(inf_nfe, "ide")
    emit = _child(inf_nfe, "emit")
    dest = _child(inf_nfe, "dest")
    total = _child(_child(inf_nfe, "total"), "ICMSTot")
    prot = _first(root, "infProt")
    chave = _value(prot, "chNFe") or inf_nfe.attrib.get("Id", "").removeprefix("NFe")
    numero = _value(ide, "nNF")
    serie = _value(ide, "serie")
    styles = _styles()

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(output_path, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=MARGIN, title=f"DANFE NF-e {numero}")
    story: list = []

    receipt_text = (
        f"RECEBEMOS DE {_value(emit, 'xNome')} OS PRODUTOS E/OU SERVICOS CONSTANTES "
        f"DA NOTA FISCAL ELETRONICA INDICADA ABAIXO. EMISSAO: "
        f"{_date(_value(ide, 'dhEmi') or _value(ide, 'dEmi'))} - "
        f"VALOR TOTAL: R$ {_money(_value(total, 'vNF'))} - "
        f"DESTINATARIO: {_value(dest, 'xNome')}"
    )
    receipt = Table(
        [[_p(receipt_text, styles["tiny"]), "", _p(f"NF-e\nNo {numero}\nSerie {serie}", styles["bold"])],
         [_p("DATA DE RECEBIMENTO", styles["tiny"]), _p("IDENTIFICACAO E ASSINATURA DO RECEBEDOR", styles["tiny"]), ""]],
        colWidths=[CONTENT_WIDTH * .17, CONTENT_WIDTH * .63, CONTENT_WIDTH * .20],
        rowHeights=[13 * mm, 9 * mm],
    )
    receipt.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), .55, BLACK),
        ("SPAN", (0, 0), (1, 0)),
        ("SPAN", (2, 0), (2, 1)),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (2, 0), (2, 1), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.extend([receipt, Spacer(1, 3 * mm)])

    emit_address = _child(emit, "enderEmit")
    emit_location = " - ".join(filter(None, [_value(emit_address, "xMun"), _value(emit_address, "UF")]))
    emit_street = ", ".join(filter(None, [_value(emit_address, "xLgr"), _value(emit_address, "nro")]))
    emit_text = "<font size='5.5'>IDENTIFICACAO DO EMITENTE</font><br/><b>%s</b><br/><font size='7'>%s<br/>%s<br/>%s</font>" % (
        _escape(_value(emit, "xNome")),
        _escape(_value(emit, "xFant")),
        _escape(emit_street),
        _escape(emit_location),
    )
    barcode = code128.Code128(chave, barHeight=10 * mm, barWidth=.18 * mm) if chave else Spacer(1, 10 * mm)
    access = Table([[barcode], [_p(" ".join(chave[i:i + 4] for i in range(0, len(chave), 4)), styles["small_center"])]] , colWidths=[CONTENT_WIDTH * .39])
    header = Table(
        [[Paragraph(emit_text, styles["small_center"]), _p("DANFE", styles["title"]), access],
         [_p("DOCUMENTO AUXILIAR DA NOTA FISCAL ELETRONICA", styles["small_center"]), _p(f"NF-e No {numero}\nSERIE {serie}", styles["bold"]), _box_label("CHAVE DE ACESSO", chave, styles)]],
        colWidths=[CONTENT_WIDTH * .35, CONTENT_WIDTH * .26, CONTENT_WIDTH * .39],
    )
    header.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .7, BLACK), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("SPAN", (2, 0), (2, 0)), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    story.extend([header, Spacer(1, 2 * mm)])

    operation = Table([[
        _box_label("NATUREZA DA OPERACAO", _value(ide, "natOp"), styles),
        _box_label("PROTOCOLO DE AUTORIZACAO", " - ".join(filter(None, [_value(prot, "nProt"), _date(_value(prot, "dhRecbto"))])), styles),
        _box_label("EMISSAO", _date(_value(ide, "dhEmi") or _value(ide, "dEmi")), styles),
    ]], colWidths=[CONTENT_WIDTH * .42, CONTENT_WIDTH * .38, CONTENT_WIDTH * .20])
    operation.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .45, BLACK), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    story.extend([operation, Spacer(1, 2 * mm)])
    story.extend(_party_table("EMITENTE", emit, styles))
    story.append(Spacer(1, 2 * mm))
    story.extend(_party_table("DESTINATARIO / REMETENTE", dest, styles))
    story.append(Spacer(1, 2 * mm))

    totals_section = Table([[_p("CALCULO DO IMPOSTO", styles["section"])]], colWidths=[CONTENT_WIDTH])
    totals_section.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), .6, BLACK), ("LEFTPADDING", (0, 0), (-1, -1), 1), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    total_fields = [
        ("BASE CALC. ICMS", "vBC"), ("VALOR ICMS", "vICMS"),
        ("BASE ICMS ST", "vBCST"), ("VALOR ICMS ST", "vST"),
        ("V. IMPORTACAO", "vII"), ("V. ICMS UF REMET.", "vICMSUFRemet"),
        ("V. FCP UF DEST.", "vFCPUFDest"), ("VALOR PIS", "vPIS"),
        ("TOTAL PRODUTOS", "vProd"), ("VALOR FRETE", "vFrete"),
        ("VALOR SEGURO", "vSeg"), ("DESCONTO", "vDesc"),
        ("OUTRAS DESPESAS", "vOutro"), ("VALOR IPI", "vIPI"),
        ("V. ICMS UF DEST.", "vICMSUFDest"), ("V. TOT. TRIB.", "vTotTrib"),
        ("VALOR COFINS", "vCOFINS"), ("TOTAL DA NOTA", "vNF"),
    ]
    total_rows = []
    for start in (0, 9):
        total_rows.append([_box_label(label, _money(_value(total, field)), styles, "right") for label, field in total_fields[start:start + 9]])
    totals = Table(total_rows, colWidths=[CONTENT_WIDTH / 9] * 9)
    totals.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .45, BLACK), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    story.extend([totals_section, totals, Spacer(1, 2 * mm)])

    transp = _child(inf_nfe, "transp")
    transporta = _child(transp, "transporta")
    veic = _child(transp, "veicTransp")
    vol = _child(transp, "vol")
    freight_map = {"0": "0-Por conta do Remetente", "1": "1-Por conta do Destinatario", "2": "2-Por conta de Terceiros", "9": "9-Sem frete"}
    transport_section = Table([[_p("TRANSPORTADOR / VOLUMES TRANSPORTADOS", styles["section"])]], colWidths=[CONTENT_WIDTH])
    transport_section.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), .6, BLACK), ("LEFTPADDING", (0, 0), (-1, -1), 1), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    transport_data = [
        [_box_label("NOME / RAZAO SOCIAL", _value(transporta, "xNome"), styles), _box_label("FRETE", freight_map.get(_value(transp, "modFrete"), _value(transp, "modFrete")), styles), _box_label("CODIGO ANTT", _value(veic, "RNTC"), styles), _box_label("PLACA / UF", " / ".join(filter(None, [_value(veic, "placa"), _value(veic, "UF")])), styles), _box_label("CNPJ / CPF", _value(transporta, "CNPJ") or _value(transporta, "CPF"), styles)],
        [_box_label("ENDERECO", _value(transporta, "xEnder"), styles), _box_label("MUNICIPIO / UF", " / ".join(filter(None, [_value(transporta, "xMun"), _value(transporta, "UF")])), styles), _box_label("QUANTIDADE", _value(vol, "qVol"), styles), _box_label("ESPECIE / MARCA", " / ".join(filter(None, [_value(vol, "esp"), _value(vol, "marca")])), styles), _box_label("PESO BRUTO / LIQUIDO", " / ".join(filter(None, [_value(vol, "pesoB"), _value(vol, "pesoL")])), styles)],
    ]
    transport = Table(transport_data, colWidths=[CONTENT_WIDTH * .29, CONTENT_WIDTH * .20, CONTENT_WIDTH * .14, CONTENT_WIDTH * .17, CONTENT_WIDTH * .20])
    transport.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), .4, BLACK), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story.extend([transport_section, transport, Spacer(1, 2 * mm)])

    product_header = ["CODIGO", "DESCRICAO DOS PRODUTOS / SERVICOS", "NCM/SH", "CST", "CFOP", "UN", "QUANT", "V. UNIT", "V. TOTAL", "V. DESC", "B. ICMS", "V. ICMS", "V. IPI", "ALIQ. ICMS", "ALIQ. IPI"]
    product_rows = [[_p(item, styles["tiny"]) for item in product_header]]
    for det in (item for item in inf_nfe if _name(item.tag) == "det"):
        prod = _child(det, "prod")
        imposto = _child(det, "imposto")
        product_rows.append([
            _p(_value(prod, "cProd"), styles["tiny"]),
            _p(_value(prod, "xProd"), styles["tiny"]),
            _p(_value(prod, "NCM"), styles["tiny"]),
            _p(_value(_first(imposto, "ICMS00"), "CST") or _value(_first(imposto, "ICMS10"), "CST") or _value(_first(imposto, "ICMSSN102"), "CSOSN"), styles["tiny"]),
            _p(_value(prod, "CFOP"), styles["tiny"]),
            _p(_value(prod, "uCom"), styles["tiny"]),
            _p(_qty(_value(prod, "qCom")), styles["small_right"]),
            _p(_money(_value(prod, "vUnCom")), styles["small_right"]),
            _p(_money(_value(prod, "vProd")), styles["small_right"]),
            _p(_money(_value(prod, "vDesc")), styles["small_right"]),
            _p(_money(_value(_first(imposto, "ICMS00"), "vBC") or _value(_first(imposto, "ICMS10"), "vBC")), styles["small_right"]),
            _p(_money(_value(_first(imposto, "ICMS00"), "vICMS") or _value(_first(imposto, "ICMS10"), "vICMS")), styles["small_right"]),
            _p(_money(_value(_first(imposto, "IPITrib"), "vIPI")), styles["small_right"]),
            _p(_money(_value(_first(imposto, "ICMS00"), "pICMS") or _value(_first(imposto, "ICMS10"), "pICMS")), styles["small_right"]),
            _p(_money(_value(_first(imposto, "IPITrib"), "pIPI")), styles["small_right"]),
        ])
    products = Table(product_rows, colWidths=[13*mm, 46*mm, 12*mm, 8*mm, 9*mm, 7*mm, 11*mm, 13*mm, 13*mm, 11*mm, 11*mm, 11*mm, 10*mm, 9*mm, 9*mm], repeatRows=1)
    products.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), GRAY), ("TEXTCOLOR", (0, 0), (-1, 0), BLACK), ("GRID", (0, 0), (-1, -1), .3, colors.HexColor("#888888")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ALIGN", (0, 0), (-1, 0), "CENTER"), ("LEFTPADDING", (0, 0), (-1, -1), 1), ("RIGHTPADDING", (0, 0), (-1, -1), 1), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    products_section = Table([[_p("DADOS DOS PRODUTOS / SERVICOS", styles["section"])]], colWidths=[CONTENT_WIDTH])
    products_section.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), .6, BLACK), ("LEFTPADDING", (0, 0), (-1, -1), 1), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    story.extend([products_section, products, Spacer(1, 2 * mm)])

    additional = _value(_child(inf_nfe, "infAdic"), "infCpl")
    if additional:
        info = Table([[_box_label("INFORMACOES COMPLEMENTARES", additional, styles), _box_label("RESERVADO AO FISCO", "", styles)]], colWidths=[CONTENT_WIDTH * .66, CONTENT_WIDTH * .34])
        info.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), .45, BLACK), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        story.append(info)

    doc.build(story)
    return output_path


def gerar_danfes_pdf(xml_paths: list[str], output_path: str) -> str:
    """Gera um unico PDF para uma ou varias NF-e selecionadas."""
    if not xml_paths:
        raise ValueError("Nenhum XML foi selecionado.")
    if len(xml_paths) == 1:
        return gerar_danfe_pdf(xml_paths[0], output_path)

    writer = PdfWriter()
    with tempfile.TemporaryDirectory(prefix="danfes_") as temp_dir:
        for index, xml_path in enumerate(xml_paths, 1):
            temp_pdf = str(Path(temp_dir) / f"danfe_{index}.pdf")
            gerar_danfe_pdf(xml_path, temp_pdf)
            reader = PdfReader(temp_pdf)
            for page in reader.pages:
                writer.add_page(page)

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "wb") as stream:
            writer.write(stream)
    return output_path
