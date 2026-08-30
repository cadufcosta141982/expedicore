from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from services.config_store import AUTHOR
from services.romaneio_utils import format_quantidade

COLOR_PRIMARY = "1E3A5F"
COLOR_LIGHT = "F1F5F9"
COLOR_BORDER = "CBD5E1"
COLOR_WHITE = "FFFFFF"
LAST_COL = 5


def _thin_border() -> Border:
    side = Side(style="thin", color=COLOR_BORDER)
    return Border(left=side, right=side, top=side, bottom=side)


def _fill(hex_color: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex_color)


def gerar_romaneio_excel(
    output_path: str,
    numero_romaneio: str,
    data: str,
    operador: str,
    itens: list[dict],
    logo_path: str = "",
) -> str:
    wb = Workbook()
    ws = wb.active
    ws.title = "Romaneio"

    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 10
    ws.column_dimensions["C"].width = 42
    ws.column_dimensions["D"].width = 20
    ws.column_dimensions["E"].width = 20

    title_font = Font(name="Calibri", size=16, bold=True, color=COLOR_WHITE)
    label_font = Font(name="Calibri", size=9, bold=True, color="64748B")
    value_font = Font(name="Calibri", size=12, bold=True, color="0F172A")
    header_font = Font(name="Calibri", size=11, bold=True, color=COLOR_WHITE)
    body_font = Font(name="Calibri", size=11, color="0F172A")
    code_font = Font(name="Calibri", size=11, bold=True, color=COLOR_PRIMARY)
    sigla_font = Font(name="Calibri", size=11, bold=True, color="2563EB")
    footer_font = Font(name="Calibri", size=9, color="64748B")

    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left = Alignment(horizontal="left", vertical="center", wrap_text=True)
    right = Alignment(horizontal="right", vertical="center")

    start_row = 1
    if logo_path and Path(logo_path).exists():
        try:
            img = XLImage(logo_path)
            img.width = 140
            img.height = 70
            ws.add_image(img, "A1")
            start_row = 5
        except Exception:
            start_row = 1

    title_row = start_row
    ws.merge_cells(
        start_row=title_row, start_column=1, end_row=title_row, end_column=LAST_COL
    )
    title_cell = ws.cell(title_row, 1, "ROMANEIO DE SEPARAÇÃO LOGÍSTICA")
    title_cell.font = title_font
    title_cell.fill = _fill(COLOR_PRIMARY)
    title_cell.alignment = center
    ws.row_dimensions[title_row].height = 34

    meta_row = title_row + 2
    labels = ["Nº DO ROMANEIO", "DATA", "OPERADOR / SEPARADOR"]
    values = [
        numero_romaneio or "—",
        data or datetime.now().strftime("%d/%m/%Y"),
        operador or "—",
    ]

    for col, label in enumerate(labels, 1):
        cell = ws.cell(meta_row, col, label)
        cell.font = label_font
        cell.fill = _fill(COLOR_LIGHT)
        cell.alignment = left
        cell.border = _thin_border()

    value_row = meta_row + 1
    for col, value in enumerate(values, 1):
        cell = ws.cell(value_row, col, value)
        cell.font = value_font
        cell.alignment = left
        cell.border = _thin_border()
    ws.row_dimensions[value_row].height = 26

    section_row = value_row + 2
    ws.merge_cells(
        start_row=section_row, start_column=1, end_row=section_row, end_column=LAST_COL
    )
    section_cell = ws.cell(section_row, 1, "LISTA DE ITENS PARA SEPARAÇÃO")
    section_cell.font = Font(name="Calibri", size=12, bold=True, color=COLOR_PRIMARY)
    section_cell.alignment = left

    header_row = section_row + 1
    headers = [
        "Código do Produto",
        "Sigla",
        "Descrição do Produto",
        "Quantidade a Ser Separada",
        "Quantidade Separada (Visto)",
    ]
    for col, header in enumerate(headers, 1):
        cell = ws.cell(header_row, col, header)
        cell.font = header_font
        cell.fill = _fill(COLOR_PRIMARY)
        cell.alignment = center
        cell.border = _thin_border()
    ws.row_dimensions[header_row].height = 28

    data_row = header_row + 1
    for idx, item in enumerate(itens):
        row = data_row + idx
        qtd = format_quantidade(
            item.get("quantidade_display", item.get("quantidade", ""))
        )
        row_values = [
            item.get("codigo", ""),
            item.get("sigla", ""),
            item.get("descricao", ""),
            qtd,
            "",
        ]
        fonts = [code_font, sigla_font, body_font, body_font, body_font]
        aligns = [center, center, left, center, center]
        bg = COLOR_WHITE if idx % 2 == 0 else COLOR_LIGHT

        for col, (value, font, align) in enumerate(
            zip(row_values, fonts, aligns, strict=True), 1
        ):
            cell = ws.cell(row, col, value)
            cell.font = font
            cell.alignment = align
            cell.fill = _fill(bg)
            cell.border = _thin_border()
        ws.row_dimensions[row].height = 22

    footer_row = data_row + len(itens) + 2
    ws.cell(footer_row, 1, f"Total de itens: {len(itens)}").font = body_font
    ws.merge_cells(
        start_row=footer_row, start_column=2, end_row=footer_row, end_column=LAST_COL
    )
    sign_cell = ws.cell(
        footer_row, 2, "Assinatura do separador: ___________________________"
    )
    sign_cell.font = body_font
    sign_cell.alignment = right

    info_row = footer_row + 1
    ws.merge_cells(
        start_row=info_row, start_column=1, end_row=info_row, end_column=LAST_COL
    )
    info_cell = ws.cell(
        info_row,
        1,
        f"Documento gerado em {datetime.now().strftime('%d/%m/%Y às %H:%M')} | "
        f"Desenvolvido por {AUTHOR} — EXPEDICORE",
    )
    info_cell.font = footer_font
    info_cell.alignment = center

    wb.save(output_path)
    return output_path
