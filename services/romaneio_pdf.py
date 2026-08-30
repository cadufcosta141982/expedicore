from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from services.config_store import AUTHOR
from services.romaneio_utils import format_quantidade

PAGE_WIDTH, PAGE_HEIGHT = landscape(A4)
MARGIN = 1.0 * cm
CONTENT_WIDTH = PAGE_WIDTH - 2 * MARGIN

COLOR_PRIMARY = colors.HexColor("#1e3a5f")
COLOR_ACCENT = colors.HexColor("#2563eb")
COLOR_LIGHT = colors.HexColor("#f1f5f9")
COLOR_BORDER = colors.HexColor("#cbd5e1")
COLOR_TEXT = colors.HexColor("#0f172a")
COLOR_MUTED = colors.HexColor("#64748b")


def _styles() -> dict[str, ParagraphStyle]:
    return {
        "title": ParagraphStyle(
            "Title",
            fontName="Helvetica-Bold",
            fontSize=16,
            textColor=colors.white,
            alignment=TA_CENTER,
            leading=20,
        ),
        "section": ParagraphStyle(
            "Section",
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=COLOR_PRIMARY,
            alignment=TA_LEFT,
            spaceBefore=4,
            spaceAfter=8,
        ),
        "label": ParagraphStyle(
            "Label",
            fontName="Helvetica-Bold",
            fontSize=9,
            textColor=COLOR_MUTED,
            alignment=TA_LEFT,
            leading=11,
        ),
        "value": ParagraphStyle(
            "Value",
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=COLOR_TEXT,
            alignment=TA_LEFT,
            leading=14,
        ),
        "th": ParagraphStyle(
            "TH",
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=colors.white,
            alignment=TA_CENTER,
            leading=12,
        ),
        "td": ParagraphStyle(
            "TD",
            fontName="Helvetica",
            fontSize=10,
            textColor=COLOR_TEXT,
            alignment=TA_LEFT,
            leading=13,
        ),
        "td_center": ParagraphStyle(
            "TDCenter",
            fontName="Helvetica",
            fontSize=10,
            textColor=COLOR_TEXT,
            alignment=TA_CENTER,
            leading=13,
        ),
        "td_code": ParagraphStyle(
            "TDCode",
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=COLOR_PRIMARY,
            alignment=TA_CENTER,
            leading=13,
        ),
        "footer": ParagraphStyle(
            "Footer",
            fontName="Helvetica",
            fontSize=8,
            textColor=COLOR_MUTED,
            alignment=TA_CENTER,
        ),
        "td_right": ParagraphStyle(
            "TDRight",
            fontName="Helvetica",
            fontSize=10,
            textColor=COLOR_TEXT,
            alignment=TA_RIGHT,
            leading=13,
        ),
    }


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    safe = str(text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return Paragraph(safe, style)


def gerar_romaneio_pdf(
    output_path: str,
    numero_romaneio: str,
    data: str,
    operador: str,
    itens: list[dict],
    logo_path: str = "",
) -> str:
    doc = SimpleDocTemplate(
        output_path,
        pagesize=landscape(A4),
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN,
    )

    s = _styles()
    story: list = []

    logo_width = 4 * cm
    if logo_path and Path(logo_path).exists():
        img = Image(logo_path, width=logo_width, height=2 * cm)
        img.hAlign = "LEFT"
        header_left = img
    else:
        header_left = Spacer(logo_width, 2 * cm)

    title_box = Table(
        [[_p("ROMANEIO DE SEPARAÇÃO LOGÍSTICA", s["title"])]],
        colWidths=[CONTENT_WIDTH - logo_width],
    )
    title_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), COLOR_PRIMARY),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 16),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 16),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )

    header_table = Table(
        [[header_left, title_box]],
        colWidths=[logo_width, CONTENT_WIDTH - logo_width],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    story.append(header_table)
    story.append(Spacer(1, 0.5 * cm))

    data_fmt = data or datetime.now().strftime("%d/%m/%Y")
    meta_table = Table(
        [
            [
                _p("Nº DO ROMANEIO", s["label"]),
                _p("DATA", s["label"]),
                _p("OPERADOR / SEPARADOR", s["label"]),
            ],
            [
                _p(numero_romaneio or "—", s["value"]),
                _p(data_fmt, s["value"]),
                _p(operador or "—", s["value"]),
            ],
        ],
        colWidths=[CONTENT_WIDTH / 3] * 3,
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), COLOR_LIGHT),
                ("BACKGROUND", (0, 1), (-1, 1), colors.white),
                ("BOX", (0, 0), (-1, -1), 0.8, COLOR_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, COLOR_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, 0), 10),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 5),
                ("TOPPADDING", (0, 1), (-1, 1), 8),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 12),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 0.6 * cm))

    story.append(_p("LISTA DE ITENS PARA SEPARAÇÃO", s["section"]))
    story.append(
        HRFlowable(
            width=CONTENT_WIDTH,
            thickness=2,
            color=COLOR_ACCENT,
            spaceBefore=0,
            spaceAfter=12,
        )
    )

    col_codigo = 3.0 * cm
    col_sigla = 2.8 * cm
    col_qtd_sep = 4.2 * cm
    col_visto = 4.2 * cm
    col_descricao = CONTENT_WIDTH - col_codigo - col_sigla - col_qtd_sep - col_visto

    table_data = [
        [
            _p("Código", s["th"]),
            _p("Sigla", s["th"]),
            _p("Descrição do Produto", s["th"]),
            _p("Quantidade a Ser Separada", s["th"]),
            _p("Quantidade Separada (Visto)", s["th"]),
        ]
    ]

    for item in itens:
        qtd = format_quantidade(
            item.get("quantidade_display", item.get("quantidade", ""))
        )
        table_data.append(
            [
                _p(item.get("codigo", ""), s["td_code"]),
                _p(item.get("sigla", ""), s["td_center"]),
                _p(item.get("descricao", ""), s["td"]),
                _p(qtd, s["td_center"]),
                _p("", s["td_center"]),
            ]
        )

    items_table = Table(
        table_data,
        colWidths=[col_codigo, col_sigla, col_descricao, col_qtd_sep, col_visto],
        repeatRows=1,
    )
    items_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), COLOR_PRIMARY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("ALIGN", (2, 1), (2, -1), "LEFT"),
                ("BOX", (0, 0), (-1, -1), 0.8, COLOR_BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, COLOR_BORDER),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, COLOR_LIGHT]),
                ("TOPPADDING", (0, 0), (-1, 0), 12),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                ("TOPPADDING", (0, 1), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 1), (-1, -1), 10),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(items_table)
    story.append(Spacer(1, 0.7 * cm))

    total_itens = len(itens)
    footer_info = Table(
        [
            [
                _p(f"Total de itens: <b>{total_itens}</b>", s["td"]),
                _p(
                    "Assinatura do separador: ________________________________",
                    s["td_right"],
                ),
            ]
        ],
        colWidths=[CONTENT_WIDTH * 0.3, CONTENT_WIDTH * 0.7],
    )
    footer_info.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(footer_info)
    story.append(Spacer(1, 0.3 * cm))
    story.append(
        _p(
            f"Documento gerado em {datetime.now().strftime('%d/%m/%Y às %H:%M')} | "
            f"Desenvolvido por {AUTHOR} — EXPEDICORE",
            s["footer"],
        )
    )

    doc.build(story)
    return output_path
