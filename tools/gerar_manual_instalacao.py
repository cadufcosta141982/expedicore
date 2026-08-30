from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "output" / "pdf" / "Manual_de_Instalacao_EXPEDICORE.pdf"
LOGO = ROOT / "assets" / "codevision_logo.png"

BLUE = colors.HexColor("#0057E7")
GREEN = colors.HexColor("#63B900")
DARK = colors.HexColor("#18242E")
MUTED = colors.HexColor("#5D6872")
LIGHT = colors.HexColor("#F3F6F8")
BORDER = colors.HexColor("#DCE3E8")


def styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("Title", parent=base["Title"], fontName="Helvetica-Bold", fontSize=24, leading=29, textColor=DARK, alignment=TA_LEFT, spaceAfter=8),
        "subtitle": ParagraphStyle("Subtitle", parent=base["Normal"], fontName="Helvetica", fontSize=11, leading=16, textColor=MUTED, spaceAfter=14),
        "h1": ParagraphStyle("H1", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=BLUE, spaceBefore=8, spaceAfter=10),
        "h2": ParagraphStyle("H2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=DARK, spaceAfter=5),
        "body": ParagraphStyle("Body", parent=base["BodyText"], fontName="Helvetica", fontSize=10, leading=15, textColor=DARK, spaceAfter=5),
        "small": ParagraphStyle("Small", parent=base["BodyText"], fontName="Helvetica", fontSize=8.5, leading=12, textColor=MUTED),
        "step": ParagraphStyle("Step", parent=base["BodyText"], fontName="Helvetica-Bold", fontSize=13, leading=16, textColor=colors.white, alignment=TA_CENTER),
        "alert": ParagraphStyle("Alert", parent=base["BodyText"], fontName="Helvetica", fontSize=9.5, leading=14, textColor=DARK),
    }


def step(number: int, title: str, text: str, s: dict):
    badge = Table([[Paragraph(str(number), s["step"])]], colWidths=[12 * mm], rowHeights=[12 * mm])
    badge.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BLUE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("BOX", (0, 0), (-1, -1), 0, BLUE)]))
    content = [Paragraph(title, s["h2"]), Paragraph(text, s["body"])]
    card = Table([[badge, content]], colWidths=[17 * mm, 160 * mm])
    card.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("BOX", (0, 0), (-1, -1), .6, BORDER), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return KeepTogether([card, Spacer(1, 4 * mm)])


def alert(title: str, text: str, s: dict, color=GREEN):
    box = Table([["", [Paragraph(title, s["h2"]), Paragraph(text, s["alert"])]]], colWidths=[4 * mm, 173 * mm])
    box.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), color), ("BACKGROUND", (1, 0), (1, -1), colors.white), ("BOX", (0, 0), (-1, -1), .7, BORDER), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (1, 0), (1, -1), 9), ("RIGHTPADDING", (1, 0), (1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    return KeepTogether([box, Spacer(1, 5 * mm)])


def page_footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(BORDER)
    canvas.line(18 * mm, 14 * mm, 192 * mm, 14 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 9 * mm, "EXPEDICORE - Manual de instalacao v1.1.0")
    canvas.drawRightString(192 * mm, 9 * mm, f"Pagina {doc.page}")
    canvas.restoreState()


def main():
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    s = styles()
    doc = SimpleDocTemplate(str(OUTPUT), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=15 * mm, bottomMargin=20 * mm, title="Manual de Instalacao EXPEDICORE", author="EXPEDICORE")
    story = []

    if LOGO.exists():
        logo = Image(str(LOGO), width=90 * mm, height=34.9 * mm)
        logo.hAlign = "LEFT"
        story.extend([logo, Spacer(1, 4 * mm)])
    story.append(Paragraph("Manual de instalação", s["title"]))
    story.append(Paragraph("EXPEDICORE - Romaneio de Separação | Windows 10 e Windows 11", s["subtitle"]))
    story.append(alert("Antes de começar", "Utilize o instalador <b>EXPEDICORE_Romaneio_Setup.exe</b>. Feche versões anteriores do programa antes de iniciar e mantenha espaço livre no computador.", s))
    story.append(Paragraph("Instalação passo a passo", s["h1"]))
    story.append(step(1, "Abra o instalador", "Localize o arquivo <b>EXPEDICORE_Romaneio_Setup.exe</b> na pasta Downloads ou no local em que ele foi salvo. Clique duas vezes no arquivo.", s))
    story.append(step(2, "Caso o Windows mostre uma proteção", "Como o instalador ainda não possui certificado digital, o Windows pode exibir a mensagem <b>O Windows protegeu o computador</b>. Clique em <b>Mais informações</b> e depois em <b>Executar assim mesmo</b>.", s))
    story.append(step(3, "Escolha a pasta de instalação", "O assistente sugerirá uma pasta automaticamente. Para a maioria dos usuários, basta manter o local indicado e clicar em <b>Avançar</b>.", s))
    story.append(step(4, "Escolha o atalho", "Marque <b>Criar atalho na Área de Trabalho</b> se quiser abrir o EXPEDICORE diretamente pelo desktop. Depois clique em <b>Avançar</b>.", s))
    story.append(step(5, "Instale o programa", "Revise as opções e clique em <b>Instalar</b>. Aguarde a cópia dos arquivos. Ao final, deixe marcada a opção para abrir o aplicativo e clique em <b>Concluir</b>.", s))

    story.append(PageBreak())
    story.append(Paragraph("Primeiro uso", s["title"]))
    story.append(Paragraph("Configuração inicial e solução de problemas", s["subtitle"]))
    story.append(step(1, "Cadastre a base de produtos", "Na aba <b>Configuração</b>, use <b>Importar Excel</b> ou <b>Importar PDF</b> para cadastrar código, descrição e sigla dos produtos.", s))
    story.append(step(2, "Defina a unidade e o logo", "Escolha a unidade usada no romaneio. O logo EXPEDICORE já acompanha o aplicativo, mas pode ser substituído na configuração.", s))
    story.append(step(3, "Importe as notas", "Na aba <b>Importar XML</b>, escolha um arquivo ou vários XML. Selecione as notas com Ctrl ou Shift para visualizar, baixar ou imprimir vários DANFEs juntos.", s))
    story.append(step(4, "Gere o romaneio", "Abra <b>Gerar Romaneio</b>, informe número, data e operador. Atualize a lista e gere o documento em PDF ou Excel.", s))
    story.append(Paragraph("Se aparecer algum erro", s["h1"]))
    story.append(alert("Erro “Bitmap image is not valid”", "Esse problema pertencia à primeira versão do instalador. Exclua o instalador antigo e utilize o arquivo corrigido, gerado novamente após a remoção da imagem incompatível.", s, colors.HexColor("#C42B1C")))
    story.append(alert("O aplicativo não abre", "Reinicie o Windows e tente novamente. Se houver uma versão antiga instalada, remova-a em <b>Configurações &gt; Aplicativos</b> e execute o novo instalador.", s))
    story.append(alert("Proteção do antivírus", "Alguns antivírus podem analisar o arquivo por alguns segundos porque o instalador não é assinado digitalmente. Confirme que o nome do arquivo é <b>EXPEDICORE_Romaneio_Setup.exe</b>.", s))
    doc.build(story, onFirstPage=page_footer, onLaterPages=page_footer)
    print(OUTPUT)


if __name__ == "__main__":
    main()
