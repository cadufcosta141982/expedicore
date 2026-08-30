from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from services.config_store import AUTHOR

COLOR_PRIMARY = "1E3A5F"
COLOR_LIGHT = "F1F5F9"
COLOR_BORDER = "CBD5E1"
COLOR_WHITE = "FFFFFF"


def _thin_border() -> Border:
    side = Side(style="thin", color=COLOR_BORDER)
    return Border(left=side, right=side, top=side, bottom=side)


def _fill(hex_color: str) -> PatternFill:
    return PatternFill("solid", fgColor=hex_color)


def _write_section_title(ws, row: int, title: str, last_col: int = 6) -> int:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
    cell = ws.cell(row, 1, title)
    cell.font = Font(name="Calibri", size=12, bold=True, color=COLOR_PRIMARY)
    cell.alignment = Alignment(horizontal="left", vertical="center")
    return row + 1


def _write_header_row(ws, row: int, headers: list[str]) -> int:
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row, col, header)
        cell.font = Font(name="Calibri", size=11, bold=True, color=COLOR_WHITE)
        cell.fill = _fill(COLOR_PRIMARY)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = _thin_border()
    ws.row_dimensions[row].height = 26
    return row + 1


def gerar_analise_excel(output_path: str, dados: dict) -> str:
    wb = Workbook()
    ws = wb.active
    ws.title = "Análise"

    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1

    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 16
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 18
    ws.column_dimensions["E"].width = 12
    ws.column_dimensions["F"].width = 36

    center = Alignment(horizontal="center", vertical="center")
    left = Alignment(horizontal="left", vertical="center", wrap_text=True)

    row = 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
    title = ws.cell(row, 1, "ANÁLISE DE DADOS — ROMANEIO DE SEPARAÇÃO")
    title.font = Font(name="Calibri", size=16, bold=True, color=COLOR_WHITE)
    title.fill = _fill(COLOR_PRIMARY)
    title.alignment = center
    ws.row_dimensions[row].height = 32
    row += 2

    row = _write_section_title(ws, row, "RESUMO GERAL")
    resumo_headers = ["Indicador", "Valor"]
    row = _write_header_row(ws, row, resumo_headers)
    resumo_items = [
        ("Valor Total", dados.get("valor_total_display", "")),
        ("Peso Total", dados.get("peso_total_display", "")),
        ("Quantidade de Notas", str(dados.get("qtd_notas", 0))),
    ]
    for idx, (label, value) in enumerate(resumo_items):
        bg = COLOR_WHITE if idx % 2 == 0 else COLOR_LIGHT
        ws.cell(row, 1, label).font = Font(name="Calibri", size=11, bold=True)
        ws.cell(row, 1).fill = _fill(bg)
        ws.cell(row, 1).border = _thin_border()
        ws.cell(row, 1).alignment = left
        ws.cell(row, 2, value).font = Font(name="Calibri", size=11)
        ws.cell(row, 2).fill = _fill(bg)
        ws.cell(row, 2).border = _thin_border()
        ws.cell(row, 2).alignment = left
        row += 1

    row += 1
    row = _write_section_title(ws, row, "TOTAIS POR UNIDADE")
    row = _write_header_row(ws, row, ["Unidade", "Quantidade Total"])
    unidades = dados.get("unidades", [])
    if unidades:
        for idx, unit in enumerate(unidades):
            bg = COLOR_WHITE if idx % 2 == 0 else COLOR_LIGHT
            ws.cell(row, 1, unit.get("unidade", "")).fill = _fill(bg)
            ws.cell(row, 1).border = _thin_border()
            ws.cell(row, 1).alignment = center
            ws.cell(row, 2, unit.get("display", "")).fill = _fill(bg)
            ws.cell(row, 2).border = _thin_border()
            ws.cell(row, 2).alignment = center
            row += 1
    else:
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)
        ws.cell(row, 1, "Nenhuma unidade encontrada").alignment = left
        row += 1

    row += 1
    row = _write_section_title(ws, row, "NOTAS FISCAIS IMPORTADAS")
    row = _write_header_row(
        ws,
        row,
        ["Nº NF", "Data", "Valor Total", "Peso Total", "Itens", "Arquivo"],
    )
    notas = dados.get("notas", [])
    for idx, nota in enumerate(notas):
        bg = COLOR_WHITE if idx % 2 == 0 else COLOR_LIGHT
        values = [
            nota.get("numero_nf", ""),
            nota.get("data_nf", ""),
            nota.get("valor_display", ""),
            nota.get("peso_display", ""),
            nota.get("qtd_itens", ""),
            nota.get("arquivo", ""),
        ]
        for col, value in enumerate(values, 1):
            cell = ws.cell(row, col, value)
            cell.fill = _fill(bg)
            cell.border = _thin_border()
            cell.alignment = center if col != 6 else left
        row += 1

    row += 1
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
    footer = ws.cell(
        row,
        1,
        f"Exportado em {datetime.now().strftime('%d/%m/%Y às %H:%M')} | "
        f"Desenvolvido por {AUTHOR} — EXPEDICORE",
    )
    footer.font = Font(name="Calibri", size=9, color="64748B")
    footer.alignment = center

    wb.save(output_path)
    return output_path
