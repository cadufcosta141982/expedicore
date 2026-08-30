import tkinter as tk
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
from PIL import Image

from services.config_store import (
    AUTHOR,
    UNIDADES,
    clear_database,
    get_effective_logo_path,
    load_config,
    load_database,
    save_config,
    save_database,
)
from services.paths import get_asset_path, get_default_logo_path
from services.analytics import compute_analytics
from services.analytics_excel import gerar_analise_excel
from services.db_importer import import_excel, import_pdf, merge_produtos
from services.danfe_pdf import gerar_danfes_pdf
from services.romaneio_excel import gerar_romaneio_excel
from services.romaneio_pdf import gerar_romaneio_pdf
from services.xml_parser import aggregate_items, build_db_maps, parse_multiple_xml
from ui.components import ActionButton, Card, NavButton, StatBadge
from ui.theme import COLORS, FONTS, apply_ttk_style

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class RomaneioApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("EXPEDICORE - Romaneio de Separação Logística")
        self.geometry("1240x800")
        self.minsize(1080, 700)
        self.configure(fg_color=COLORS["background"])
        self._set_window_icon()

        self.config_data = load_config()
        self.produtos = load_database()
        self.notas_xml: list[dict] = []
        self.itens_romaneio: list[dict] = []
        self._nav_buttons: list[NavButton] = []
        self._pages: dict[str, ctk.CTkFrame] = {}
        self._logo_image: ctk.CTkImage | None = None
        self._brand_logo_image: ctk.CTkImage | None = None

        apply_ttk_style()
        self._build_layout()
        self._show_page("config")
        self._refresh_all()

    def _set_window_icon(self) -> None:
        icon_path = get_asset_path("app_icon.ico")
        if icon_path.exists():
            try:
                self.iconbitmap(default=str(icon_path))
            except Exception:
                pass

    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(
            self,
            width=230,
            corner_radius=0,
            fg_color=COLORS["sidebar"],
            border_width=0,
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=14, pady=(18, 12))

        logo_frame = ctk.CTkFrame(brand, fg_color="#ffffff", corner_radius=8)
        logo_frame.pack(fill="x", pady=(0, 14))

        brand_logo_path = get_default_logo_path()
        if brand_logo_path and Path(brand_logo_path).exists():
            img = Image.open(brand_logo_path)
            self._brand_logo_image = ctk.CTkImage(img, size=(196, 79))
            ctk.CTkLabel(logo_frame, image=self._brand_logo_image, text="").pack(padx=8, pady=8)

        ctk.CTkLabel(
            brand,
            text="Romaneio de Separação",
            font=("Segoe UI", 14, "bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            brand,
            text="Soluções Logísticas",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", pady=(2, 0))

        nav_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        nav_frame.pack(fill="x", padx=10, pady=(8, 0))

        nav_items = [
            ("config", "Configuração", "⚙️"),
            ("xml", "Importar XML", "📄"),
            ("analise", "Análise de Dados", "📊"),
            ("romaneio", "Gerar Romaneio", "📋"),
        ]
        for key, label, icon in nav_items:
            btn = NavButton(nav_frame, text=label, icon=icon, command=lambda k=key: self._show_page(k))
            btn.pack(fill="x", pady=4)
            self._nav_buttons.append((key, btn))

        stats_frame = ctk.CTkFrame(
            sidebar,
            fg_color="#ffffff",
            corner_radius=8,
            border_width=1,
            border_color=COLORS["card_border"],
        )
        stats_frame.pack(side="bottom", fill="x", padx=12, pady=16)

        self.sidebar_stat_db = ctk.CTkLabel(
            stats_frame,
            text="Produtos: 0",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
        )
        self.sidebar_stat_db.pack(anchor="w", padx=14, pady=(12, 2))

        self.sidebar_stat_xml = ctk.CTkLabel(
            stats_frame,
            text="XML: 0",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
        )
        self.sidebar_stat_xml.pack(anchor="w", padx=14, pady=2)

        self.sidebar_stat_itens = ctk.CTkLabel(
            stats_frame,
            text="Itens: 0",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
        )
        self.sidebar_stat_itens.pack(anchor="w", padx=14, pady=(2, 12))

        ctk.CTkLabel(
            sidebar,
            text=f"Desenvolvido por\n{AUTHOR}",
            font=("Segoe UI", 9),
            text_color=COLORS["text_muted"],
            justify="center",
        ).pack(side="bottom", pady=(0, 4))

        ctk.CTkLabel(
            sidebar,
            text="EXPEDICORE\nO núcleo inteligente da sua logística",
            font=("Segoe UI", 9),
            text_color=COLORS["text_muted"],
            justify="center",
        ).pack(side="bottom", pady=(0, 8))

    def _build_main_area(self) -> None:
        main = ctk.CTkFrame(self, fg_color=COLORS["background"], corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)

        self.header_frame = ctk.CTkFrame(
            main,
            fg_color=COLORS["header"],
            corner_radius=0,
            height=96,
            border_width=0,
        )
        self.header_frame.grid(row=0, column=0, sticky="ew")
        self.header_frame.grid_propagate(False)

        self.header_title = ctk.CTkLabel(
            self.header_frame,
            text="Configuração",
            font=FONTS["title"],
            text_color=COLORS["text_primary"],
        )
        self.header_title.place(x=30, y=18)

        self.header_subtitle = ctk.CTkLabel(
            self.header_frame,
            text="Configure a base de dados, unidade e logo do romaneio.",
            font=FONTS["subtitle"],
            text_color=COLORS["text_secondary"],
        )
        self.header_subtitle.place(x=30, y=58)

        self.content = ctk.CTkFrame(main, fg_color=COLORS["background"], corner_radius=0)
        self.content.grid(row=1, column=0, sticky="nsew", padx=28, pady=(18, 28))
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self._build_config_page()
        self._build_xml_page()
        self._build_analise_page()
        self._build_romaneio_page()

    def _page_titles(self) -> dict[str, tuple[str, str]]:
        return {
            "config": (
                "Configuração",
                "Configure a base de dados, unidade e logo do romaneio.",
            ),
            "xml": (
                "Importar XML",
                "Importe arquivos XML de NF-e para montar a lista de separação.",
            ),
            "analise": (
                "Análise de Dados",
                "Resumo das notas fiscais: valores, pesos e totais por unidade.",
            ),
            "romaneio": (
                "Gerar Romaneio",
                "Revise os itens e exporte o romaneio de separação em PDF ou Excel.",
            ),
        }

    def _show_page(self, page_key: str) -> None:
        for key, btn in self._nav_buttons:
            btn.set_active(key == page_key)

        title, subtitle = self._page_titles()[page_key]
        self.header_title.configure(text=title)
        self.header_subtitle.configure(text=subtitle)

        for page in self._pages.values():
            page.grid_remove()
        self._pages[page_key].grid(row=0, column=0, sticky="nsew")
        if page_key == "analise":
            self._refresh_analise()

    def _build_config_page(self) -> None:
        page = ctk.CTkScrollableFrame(self.content, fg_color="transparent")
        self._pages["config"] = page
        page.grid_columnconfigure(0, weight=1)

        badges = ctk.CTkFrame(page, fg_color="transparent")
        badges.pack(fill="x", pady=(0, 16))
        badges.grid_columnconfigure((0, 1, 2), weight=1)

        self.badge_produtos = StatBadge(badges, "Produtos na Base", "0", COLORS["accent"])
        self.badge_produtos.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.badge_unidade = StatBadge(
            badges,
            "Unidade Atual",
            self.config_data.get("unidade", "UND"),
            COLORS["success"],
        )
        self.badge_unidade.grid(row=0, column=1, sticky="ew", padx=8)

        self.badge_logo = StatBadge(badges, "Logo", "Não definido", COLORS["warning"])
        self.badge_logo.grid(row=0, column=2, sticky="ew", padx=(8, 0))

        card_db = Card(
            page,
            title="Conf 01 — Base de Dados",
            subtitle="Importe produtos com Código, Descrição e Sigla (Excel ou PDF).",
            icon="🗃️",
        )
        card_db.pack(fill="x", pady=(0, 14))

        btn_row = ctk.CTkFrame(card_db.body, fg_color="transparent")
        btn_row.pack(fill="x")
        ActionButton(btn_row, text="Importar Excel", command=self._import_excel).pack(
            side="left", padx=(0, 10)
        )
        ActionButton(
            btn_row, text="Importar PDF", command=self._import_pdf, style="secondary"
        ).pack(side="left", padx=(0, 10))
        ActionButton(
            btn_row, text="Limpar Base", command=self._clear_db, style="danger"
        ).pack(side="left")

        self.lbl_db_status = ctk.CTkLabel(
            card_db.body,
            text="",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
        )
        self.lbl_db_status.pack(anchor="w", pady=(14, 0))

        card_unit = Card(
            page,
            title="Conf 02 — Unidade do Romaneio",
            subtitle="Selecione a unidade padrão exibida no romaneio.",
            icon="📏",
        )
        card_unit.pack(fill="x", pady=(0, 14))

        self.var_unidade = tk.StringVar(value=self.config_data.get("unidade", "UND"))
        unit_row = ctk.CTkFrame(card_unit.body, fg_color="transparent")
        unit_row.pack(fill="x")

        self._unit_buttons: dict[str, ctk.CTkButton] = {}
        for unidade in UNIDADES:
            btn = ctk.CTkButton(
                unit_row,
                text=unidade,
                width=72,
                height=40,
                font=FONTS["body"],
                corner_radius=8,
                command=lambda u=unidade: self._select_unidade(u),
            )
            btn.pack(side="left", padx=(0, 8))
            self._unit_buttons[unidade] = btn

        card_logo = Card(
            page,
            title="Conf 03 — Logo do Romaneio",
            subtitle="Importe o logo em JPG para o cabeçalho do PDF.",
            icon="🖼️",
        )
        card_logo.pack(fill="x")

        logo_content = ctk.CTkFrame(card_logo.body, fg_color="transparent")
        logo_content.pack(fill="x")

        self.logo_preview_frame = ctk.CTkFrame(
            logo_content,
            width=180,
            height=100,
            fg_color="#f8fafc",
            corner_radius=10,
            border_width=1,
            border_color=COLORS["card_border"],
        )
        self.logo_preview_frame.pack(side="left", padx=(0, 16))
        self.logo_preview_frame.pack_propagate(False)

        self.logo_preview_label = ctk.CTkLabel(
            self.logo_preview_frame,
            text="Sem logo",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        )
        self.logo_preview_label.place(relx=0.5, rely=0.5, anchor="center")

        logo_actions = ctk.CTkFrame(logo_content, fg_color="transparent")
        logo_actions.pack(side="left", fill="both", expand=True)

        ActionButton(
            logo_actions, text="Importar Logo (JPG)", command=self._import_logo
        ).pack(anchor="w", pady=(0, 8))
        ActionButton(
            logo_actions, text="Remover Logo", command=self._remove_logo, style="secondary"
        ).pack(anchor="w")

        self.lbl_logo_status = ctk.CTkLabel(
            logo_actions,
            text="",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            wraplength=420,
            justify="left",
        )
        self.lbl_logo_status.pack(anchor="w", pady=(12, 0))

        self._update_unit_buttons()

    def _build_xml_page(self) -> None:
        page = ctk.CTkFrame(self.content, fg_color="transparent")
        self._pages["xml"] = page
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(2, weight=1)

        top = ctk.CTkFrame(page, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        top.grid_columnconfigure((0, 1), weight=1)

        self.badge_xml_count = StatBadge(top, "XML Importados", "0", COLORS["accent"])
        self.badge_xml_count.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.badge_xml_itens = StatBadge(top, "Total de Itens", "0", COLORS["success"])
        self.badge_xml_itens.grid(row=0, column=1, sticky="ew", padx=(8, 0))

        toolbar = Card(
            page,
            title="Arquivos XML de NF-e",
            subtitle="Importe um ou vários arquivos. Para vários DANFEs, selecione as notas com Ctrl ou Shift.",
            icon="📄",
        )
        toolbar.grid(row=1, column=0, sticky="ew", pady=(0, 14))

        btn_row = ctk.CTkFrame(toolbar.body, fg_color="transparent")
        btn_row.pack(fill="x")
        ActionButton(btn_row, text="Importar um XML", command=self._import_one_xml).pack(
            side="left", padx=(0, 10)
        )
        ActionButton(
            btn_row, text="Importar vários XML", command=self._import_many_xml, style="secondary"
        ).pack(side="left", padx=(0, 10))
        ActionButton(
            btn_row, text="Limpar Importação", command=self._clear_xml, style="danger"
        ).pack(side="left")

        separator = ctk.CTkFrame(
            toolbar.body, height=1, fg_color=COLORS["card_border"]
        )
        separator.pack(fill="x", pady=14)

        self.lbl_xml_selecionado = ctk.CTkLabel(
            toolbar.body,
            text="Selecione uma nota na tabela para acessar as ações do DANFE",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        )
        self.lbl_xml_selecionado.pack(fill="x", pady=(0, 8))

        danfe_actions = ctk.CTkFrame(toolbar.body, fg_color="transparent")
        danfe_actions.pack(fill="x")
        danfe_actions.grid_columnconfigure((0, 1), weight=1, uniform="danfe")

        ActionButton(
            danfe_actions,
            text="▣  Exibir DANFE",
            command=self._visualizar_danfe,
            style="success",
            height=42,
            font=("Segoe UI Variable Text", 12, "bold"),
        ).grid(row=0, column=0, sticky="ew", padx=(0, 5), pady=(0, 6))
        ActionButton(
            danfe_actions,
            text="⇩  Baixar PDF",
            command=self._salvar_danfe,
            style="neutral",
            height=42,
            font=("Segoe UI Variable Text", 12, "bold"),
        ).grid(row=0, column=1, sticky="ew", padx=(5, 0), pady=(0, 6))
        ActionButton(
            danfe_actions,
            text="⌑  Baixar XML",
            command=self._baixar_xml,
            style="danger",
            height=42,
            font=("Segoe UI Variable Text", 12, "bold"),
        ).grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        ActionButton(
            danfe_actions,
            text="▤  Imprimir DANFE",
            command=self._imprimir_danfe,
            style="dark",
            height=42,
            font=("Segoe UI Variable Text", 12, "bold"),
        ).grid(row=2, column=0, columnspan=2, sticky="ew")

        table_card = ctk.CTkFrame(
            page,
            fg_color=COLORS["card"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["card_border"],
        )
        table_card.grid(row=2, column=0, sticky="nsew")
        table_card.grid_columnconfigure(0, weight=1)
        table_card.grid_rowconfigure(0, weight=1)

        columns = ("arquivo", "numero_nf", "data_nf", "itens")
        self.tree_xml = ttk.Treeview(
            table_card,
            columns=columns,
            show="headings",
            selectmode="extended",
            style="Professional.Treeview",
        )
        self.tree_xml.heading("arquivo", text="Arquivo")
        self.tree_xml.heading("numero_nf", text="Nº NF")
        self.tree_xml.heading("data_nf", text="Data")
        self.tree_xml.heading("itens", text="Qtd. Itens")
        self.tree_xml.column("arquivo", width=420, minwidth=200)
        self.tree_xml.column("numero_nf", width=120, anchor=tk.CENTER)
        self.tree_xml.column("data_nf", width=140, anchor=tk.CENTER)
        self.tree_xml.column("itens", width=120, anchor=tk.CENTER)
        self.tree_xml.bind("<<TreeviewSelect>>", self._atualizar_selecao_xml)

        scroll = ttk.Scrollbar(table_card, orient=tk.VERTICAL, command=self.tree_xml.yview)
        self.tree_xml.configure(yscrollcommand=scroll.set)
        self.tree_xml.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=12)
        scroll.grid(row=0, column=1, sticky="ns", pady=12, padx=(0, 12))

    def _build_analise_page(self) -> None:
        page = ctk.CTkFrame(self.content, fg_color="transparent")
        self._pages["analise"] = page
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(3, weight=1)

        summary = ctk.CTkFrame(page, fg_color="transparent")
        summary.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        summary.grid_columnconfigure((0, 1, 2), weight=1)

        self.badge_valor_total = StatBadge(summary, "Valor Total", "R$ 0,00", COLORS["success"])
        self.badge_valor_total.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.badge_peso_total = StatBadge(summary, "Peso Total", "0,000 kg", COLORS["accent"])
        self.badge_peso_total.grid(row=0, column=1, sticky="ew", padx=8)

        self.badge_qtd_notas = StatBadge(summary, "Notas Fiscais", "0", COLORS["warning"])
        self.badge_qtd_notas.grid(row=0, column=2, sticky="ew", padx=(8, 0))

        units_card = Card(
            page,
            title="Totais por Unidade",
            subtitle="Soma das quantidades de todos os XML importados.",
            icon="📦",
        )
        units_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))

        self.units_frame = ctk.CTkFrame(units_card.body, fg_color="transparent")
        self.units_frame.pack(fill="x")
        self.lbl_sem_unidades = ctk.CTkLabel(
            self.units_frame,
            text="Importe XML na aba anterior para ver os totais.",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
        )
        self.lbl_sem_unidades.pack(anchor="w")

        notas_card = ctk.CTkFrame(
            page,
            fg_color=COLORS["card"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["card_border"],
        )
        notas_card.grid(row=3, column=0, sticky="nsew")
        notas_card.grid_columnconfigure(0, weight=1)
        notas_card.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            notas_card,
            text="NOTAS FISCAIS IMPORTADAS",
            font=FONTS["section"],
            text_color=COLORS["text_primary"],
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 8))

        table_wrap = ctk.CTkFrame(notas_card, fg_color="transparent")
        table_wrap.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        table_wrap.grid_columnconfigure(0, weight=1)
        table_wrap.grid_rowconfigure(0, weight=1)

        columns = ("numero_nf", "data_nf", "valor", "peso", "itens", "arquivo")
        self.tree_analise = ttk.Treeview(
            table_wrap,
            columns=columns,
            show="headings",
            style="Professional.Treeview",
        )
        self.tree_analise.heading("numero_nf", text="Nº NF")
        self.tree_analise.heading("data_nf", text="Data")
        self.tree_analise.heading("valor", text="Valor Total")
        self.tree_analise.heading("peso", text="Peso Total")
        self.tree_analise.heading("itens", text="Itens")
        self.tree_analise.heading("arquivo", text="Arquivo")
        self.tree_analise.column("numero_nf", width=90, anchor=tk.CENTER)
        self.tree_analise.column("data_nf", width=110, anchor=tk.CENTER)
        self.tree_analise.column("valor", width=130, anchor=tk.CENTER)
        self.tree_analise.column("peso", width=130, anchor=tk.CENTER)
        self.tree_analise.column("itens", width=70, anchor=tk.CENTER)
        self.tree_analise.column("arquivo", width=280)

        scroll = ttk.Scrollbar(table_wrap, orient=tk.VERTICAL, command=self.tree_analise.yview)
        self.tree_analise.configure(yscrollcommand=scroll.set)
        self.tree_analise.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        action_row = ctk.CTkFrame(page, fg_color="transparent")
        action_row.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        ActionButton(
            action_row, text="Exportar Excel", command=self._exportar_analise_excel, style="success", width=150
        ).pack(side="right", padx=(8, 0))
        ActionButton(
            action_row, text="Atualizar Análise", command=self._refresh_analise, width=160
        ).pack(side="right")

    def _build_romaneio_page(self) -> None:
        page = ctk.CTkFrame(self.content, fg_color="transparent")
        self._pages["romaneio"] = page
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(2, weight=1)

        form_card = Card(
            page,
            title="ROMANEIO DE SEPARAÇÃO LOGÍSTICA",
            subtitle="Preencha os dados do romaneio antes de gerar o PDF.",
            icon="📋",
        )
        form_card.grid(row=0, column=0, sticky="ew", pady=(0, 14))

        form = ctk.CTkFrame(form_card.body, fg_color="transparent")
        form.pack(fill="x")
        form.grid_columnconfigure(1, weight=1)

        fields = [
            ("Nº do Romaneio", "entry_numero", ""),
            ("Data", "entry_data", datetime.now().strftime("%d/%m/%Y")),
            ("Operador / Separador", "entry_operador", ""),
        ]
        for row, (label, attr, default) in enumerate(fields):
            ctk.CTkLabel(
                form,
                text=label,
                font=FONTS["body"],
                text_color=COLORS["text_secondary"],
            ).grid(row=row, column=0, sticky="w", pady=8, padx=(0, 16))

            entry = ctk.CTkEntry(
                form,
                height=40,
                font=FONTS["body"],
                corner_radius=8,
                border_color=COLORS["card_border"],
            )
            if default:
                entry.insert(0, default)
            entry.grid(row=row, column=1, sticky="ew", pady=8)
            setattr(self, attr, entry)

        action_top = ctk.CTkFrame(page, fg_color="transparent")
        action_top.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        ctk.CTkLabel(
            action_top,
            text="LISTA DE ITENS PARA SEPARAÇÃO",
            font=FONTS["section"],
            text_color=COLORS["text_primary"],
        ).pack(side="left")

        ActionButton(
            action_top, text="Atualizar Lista", command=self._atualizar_romaneio, width=140
        ).pack(side="right", padx=(8, 0))
        ActionButton(
            action_top, text="Gerar Excel", command=self._gerar_excel, style="secondary", width=130
        ).pack(side="right", padx=(8, 0))
        ActionButton(
            action_top, text="Gerar PDF", command=self._gerar_pdf, style="success", width=130
        ).pack(side="right")

        table_card = ctk.CTkFrame(
            page,
            fg_color=COLORS["card"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["card_border"],
        )
        table_card.grid(row=2, column=0, sticky="nsew")
        table_card.grid_columnconfigure(0, weight=1)
        table_card.grid_rowconfigure(0, weight=1)

        columns = ("codigo", "sigla", "descricao", "quantidade", "visto")
        self.tree_itens = ttk.Treeview(
            table_card,
            columns=columns,
            show="headings",
            style="Professional.Treeview",
        )
        self.tree_itens.heading("codigo", text="Código")
        self.tree_itens.heading("sigla", text="Sigla")
        self.tree_itens.heading("descricao", text="Descrição do Produto")
        self.tree_itens.heading("quantidade", text="Quantidade a Ser Separada")
        self.tree_itens.heading("visto", text="Quantidade Separada (Visto)")
        self.tree_itens.column("codigo", width=110, minwidth=90)
        self.tree_itens.column("sigla", width=80, anchor=tk.CENTER)
        self.tree_itens.column("descricao", width=360, minwidth=200)
        self.tree_itens.column("quantidade", width=180, anchor=tk.CENTER)
        self.tree_itens.column("visto", width=180, anchor=tk.CENTER)

        scroll = ttk.Scrollbar(table_card, orient=tk.VERTICAL, command=self.tree_itens.yview)
        self.tree_itens.configure(yscrollcommand=scroll.set)
        self.tree_itens.grid(row=0, column=0, sticky="nsew", padx=(12, 0), pady=12)
        scroll.grid(row=0, column=1, sticky="ns", pady=12, padx=(0, 12))

    def _select_unidade(self, unidade: str) -> None:
        self.var_unidade.set(unidade)
        self._save_unidade()
        self._update_unit_buttons()

    def _update_unit_buttons(self) -> None:
        current = self.var_unidade.get()
        for unidade, btn in self._unit_buttons.items():
            if unidade == current:
                btn.configure(
                    fg_color=COLORS["accent"],
                    hover_color=COLORS["accent_hover"],
                    text_color="#ffffff",
                )
            else:
                btn.configure(
                    fg_color="#ffffff",
                    hover_color="#e9e9e9",
                    text_color=COLORS["text_primary"],
                )
        self.badge_unidade.set_value(current, COLORS["success"])

    def _db_maps(self) -> dict[str, dict]:
        return build_db_maps(self.produtos)

    def _refresh_all(self) -> None:
        self._refresh_database_label()
        self._refresh_logo_label()
        self._refresh_xml_label()
        self._refresh_itens_tree()
        self._refresh_analise()
        self._refresh_sidebar_stats()

    def _refresh_sidebar_stats(self) -> None:
        total_itens_xml = sum(len(n["itens"]) for n in self.notas_xml)
        self.sidebar_stat_db.configure(text=f"Produtos: {len(self.produtos)}")
        self.sidebar_stat_xml.configure(text=f"XML: {len(self.notas_xml)}")
        self.sidebar_stat_itens.configure(text=f"Itens: {len(self.itens_romaneio)}")

    def _refresh_database_label(self) -> None:
        count = len(self.produtos)
        text = f"Base carregada com {count} produto(s) cadastrado(s)."
        self.lbl_db_status.configure(text=text)
        self.badge_produtos.set_value(str(count), COLORS["accent"])
        self._refresh_sidebar_stats()

    def _refresh_logo_label(self) -> None:
        logo = get_effective_logo_path(self.config_data)
        if logo and Path(logo).exists():
            self.lbl_logo_status.configure(text=f"Arquivo: {logo}")
            self.badge_logo.set_value("Definido", COLORS["success"])
            try:
                img = Image.open(logo)
                self._logo_image = ctk.CTkImage(img, size=(160, 80))
                self.logo_preview_label.configure(image=self._logo_image, text="")
            except Exception:
                self.logo_preview_label.configure(image=None, text="Erro ao carregar")
                self.badge_logo.set_value("Inválido", COLORS["danger"])
        else:
            self.lbl_logo_status.configure(text="Nenhum logo importado.")
            self.badge_logo.set_value("Não definido", COLORS["warning"])
            self._logo_image = None
            self.logo_preview_label.configure(image=None, text="Sem logo")

    def _refresh_xml_label(self) -> None:
        total_itens = sum(len(n["itens"]) for n in self.notas_xml)
        self.badge_xml_count.set_value(str(len(self.notas_xml)), COLORS["accent"])
        self.badge_xml_itens.set_value(str(total_itens), COLORS["success"])

        for item in self.tree_xml.get_children():
            self.tree_xml.delete(item)
        for index, nota in enumerate(self.notas_xml):
            self.tree_xml.insert(
                "",
                tk.END,
                iid=str(index),
                values=(
                    nota["arquivo"],
                    nota.get("numero_nf", ""),
                    nota.get("data_nf", ""),
                    len(nota["itens"]),
                ),
            )
        if hasattr(self, "lbl_xml_selecionado"):
            self.lbl_xml_selecionado.configure(
                text="Selecione uma nota na tabela para acessar as ações do DANFE"
            )
        self._refresh_sidebar_stats()
        self._refresh_analise()

    def _refresh_analise(self) -> None:
        if not hasattr(self, "tree_analise"):
            return

        dados = compute_analytics(self.notas_xml)
        self.badge_valor_total.set_value(dados["valor_total_display"], COLORS["success"])
        self.badge_peso_total.set_value(dados["peso_total_display"], COLORS["accent"])
        self.badge_qtd_notas.set_value(str(dados["qtd_notas"]), COLORS["warning"])

        for widget in self.units_frame.winfo_children():
            widget.destroy()

        if dados["unidades"]:
            for idx, unit in enumerate(dados["unidades"]):
                badge = StatBadge(
                    self.units_frame,
                    unit["unidade"],
                    unit["display"],
                    COLORS["accent"],
                )
                badge.grid(row=0, column=idx, sticky="ew", padx=(0, 8), pady=4)
                self.units_frame.grid_columnconfigure(idx, weight=1)
        else:
            ctk.CTkLabel(
                self.units_frame,
                text="Nenhuma unidade encontrada nos XML importados.",
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
            ).pack(anchor="w")

        for item in self.tree_analise.get_children():
            self.tree_analise.delete(item)
        for nota in dados["notas"]:
            self.tree_analise.insert(
                "",
                tk.END,
                values=(
                    nota.get("numero_nf", ""),
                    nota.get("data_nf", ""),
                    nota.get("valor_display", ""),
                    nota.get("peso_display", ""),
                    nota.get("qtd_itens", ""),
                    nota.get("arquivo", ""),
                ),
            )

    def _refresh_itens_tree(self) -> None:
        for item in self.tree_itens.get_children():
            self.tree_itens.delete(item)
        for item in self.itens_romaneio:
            self.tree_itens.insert(
                "",
                tk.END,
                values=(
                    item["codigo"],
                    item.get("sigla", ""),
                    item["descricao"],
                    item.get("quantidade_display", item["quantidade"]),
                    "",
                ),
            )
        self._refresh_sidebar_stats()

    def _import_excel(self) -> None:
        path = filedialog.askopenfilename(
            title="Importar base Excel",
            filetypes=[("Excel", "*.xlsx *.xls"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            novos = import_excel(path)
            self.produtos = merge_produtos(self.produtos, novos)
            save_database(self.produtos)
            self._refresh_database_label()
            messagebox.showinfo("Sucesso", f"{len(novos)} produto(s) importado(s) do Excel.")
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao importar Excel:\n{exc}")

    def _import_pdf(self) -> None:
        path = filedialog.askopenfilename(
            title="Importar base PDF",
            filetypes=[("PDF", "*.pdf"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            novos = import_pdf(path)
            self.produtos = merge_produtos(self.produtos, novos)
            save_database(self.produtos)
            self._refresh_database_label()
            messagebox.showinfo("Sucesso", f"{len(novos)} produto(s) importado(s) do PDF.")
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao importar PDF:\n{exc}")

    def _clear_db(self) -> None:
        if not self.produtos:
            messagebox.showinfo("Info", "A base de dados já está vazia.")
            return
        if messagebox.askyesno("Confirmar", "Deseja limpar toda a base de dados?"):
            clear_database()
            self.produtos = []
            self._refresh_database_label()
            messagebox.showinfo("Sucesso", "Base de dados limpa.")

    def _save_unidade(self) -> None:
        self.config_data["unidade"] = self.var_unidade.get()
        save_config(self.config_data)
        self.badge_unidade.set_value(self.var_unidade.get(), COLORS["success"])

    def _import_logo(self) -> None:
        path = filedialog.askopenfilename(
            title="Importar logo",
            filetypes=[("Imagem JPG", "*.jpg *.jpeg"), ("Todos", "*.*")],
        )
        if not path:
            return
        self.config_data["logo_path"] = path
        save_config(self.config_data)
        self._refresh_logo_label()
        messagebox.showinfo("Sucesso", "Logo importado com sucesso.")

    def _remove_logo(self) -> None:
        default_logo = get_default_logo_path()
        self.config_data["logo_path"] = default_logo
        save_config(self.config_data)
        self._refresh_logo_label()

    def _import_one_xml(self) -> None:
        path = filedialog.askopenfilename(
            title="Importar XML",
            filetypes=[("XML", "*.xml"), ("Todos", "*.*")],
        )
        if not path:
            return
        self._process_xml_files([path])

    def _import_many_xml(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Importar vários XML",
            filetypes=[("XML", "*.xml"), ("Todos", "*.*")],
        )
        if not paths:
            return
        self._process_xml_files(list(paths))

    def _process_xml_files(self, paths: list[str]) -> None:
        try:
            novas_notas, erros = parse_multiple_xml(paths, self._db_maps())
            existentes = {
                n.get("chave_acesso") or n.get("caminho_origem") or n["arquivo"]
                for n in self.notas_xml
            }
            adicionadas = []
            duplicadas = 0
            for nota in novas_notas:
                identificador = (
                    nota.get("chave_acesso")
                    or nota.get("caminho_origem")
                    or nota["arquivo"]
                )
                if identificador in existentes:
                    duplicadas += 1
                    continue
                existentes.add(identificador)
                adicionadas.append(nota)
            self.notas_xml.extend(adicionadas)
            self._refresh_xml_label()
            self._refresh_analise()
            resumo = [f"{len(adicionadas)} XML importado(s)."]
            if duplicadas:
                resumo.append(f"{duplicadas} XML duplicado(s) ignorado(s).")
            if erros:
                detalhes = "\n".join(
                    f"- {item['arquivo']}: {item['erro']}" for item in erros[:8]
                )
                if len(erros) > 8:
                    detalhes += f"\n- ... e mais {len(erros) - 8} arquivo(s)."
                messagebox.showwarning(
                    "Importação concluída com avisos",
                    "\n".join(resumo)
                    + f"\n\n{len(erros)} arquivo(s) não puderam ser importados:\n{detalhes}",
                )
            else:
                messagebox.showinfo("Importação concluída", "\n".join(resumo))
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao importar XML:\n{exc}")

    def _clear_xml(self) -> None:
        if not self.notas_xml:
            messagebox.showinfo("Info", "Nenhum XML importado.")
            return
        if messagebox.askyesno("Confirmar", "Deseja limpar todos os XML importados?"):
            self.notas_xml = []
            self.itens_romaneio = []
            self._refresh_xml_label()
            self._refresh_itens_tree()
            self._refresh_analise()
            messagebox.showinfo("Sucesso", "Importação de XML limpa.")

    def _notas_xml_selecionadas(self) -> list[dict]:
        selecionados = self.tree_xml.selection()
        if not selecionados:
            messagebox.showwarning(
                "Selecionar nota",
                "Selecione uma nota ou várias notas na tabela de XML.\n\n"
                "Para selecionar várias, mantenha Ctrl ou Shift pressionado.",
            )
            return []
        try:
            return [self.notas_xml[int(item)] for item in selecionados]
        except (ValueError, IndexError):
            messagebox.showerror("Erro", "Não foi possível identificar as notas selecionadas.")
            return []

    def _atualizar_selecao_xml(self, _event=None) -> None:
        selecionados = self.tree_xml.selection()
        if not selecionados:
            texto = "Selecione uma nota na tabela para acessar as ações do DANFE"
        elif len(selecionados) > 1:
            texto = f"{len(selecionados)} notas selecionadas - será gerado um único arquivo"
        else:
            try:
                nota = self.notas_xml[int(selecionados[0])]
                chave = nota.get("chave_acesso") or "Chave de acesso não informada"
                texto = f"Chave de acesso: {chave}"
            except (ValueError, IndexError):
                texto = "Nota selecionada"
        self.lbl_xml_selecionado.configure(text=texto)

    def _baixar_xml(self) -> None:
        notas = self._notas_xml_selecionadas()
        if not notas:
            return
        caminhos = [Path(nota.get("caminho_origem", "")) for nota in notas]
        if any(not path.exists() for path in caminhos):
            messagebox.showerror("Erro", "Um ou mais arquivos XML originais não estão disponíveis.")
            return

        if len(caminhos) == 1:
            output = filedialog.asksaveasfilename(
                title="Baixar XML da NF-e",
                defaultextension=".xml",
                filetypes=[("XML", "*.xml")],
                initialfile=caminhos[0].name,
            )
            if not output:
                return
            shutil.copy2(caminhos[0], output)
            messagebox.showinfo("XML salvo", f"Arquivo salvo em:\n{output}")
            return

        pasta = filedialog.askdirectory(title="Escolher pasta para baixar os XML")
        if not pasta:
            return
        destino = Path(pasta)
        for origem in caminhos:
            arquivo_destino = destino / origem.name
            contador = 2
            while arquivo_destino.exists():
                arquivo_destino = destino / f"{origem.stem}_{contador}{origem.suffix}"
                contador += 1
            shutil.copy2(origem, arquivo_destino)
        messagebox.showinfo("XML salvos", f"{len(caminhos)} arquivos salvos em:\n{pasta}")

    def _caminhos_xml_selecionados(self) -> list[str]:
        notas = self._notas_xml_selecionadas()
        if not notas:
            return []
        caminhos = [nota.get("caminho_origem", "") for nota in notas]
        indisponiveis = [path for path in caminhos if not path or not Path(path).exists()]
        if indisponiveis:
            messagebox.showerror(
                "Erro",
                "Um ou mais arquivos XML originais não estão mais disponíveis.",
            )
            return []
        return caminhos

    def _visualizar_danfe(self) -> None:
        xml_paths = self._caminhos_xml_selecionados()
        if not xml_paths:
            return
        try:
            output = str(Path(tempfile.gettempdir()) / "DANFE_visualizacao.pdf")
            gerar_danfes_pdf(xml_paths, output)
            os.startfile(output)
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao visualizar o DANFE:\n{exc}")

    def _salvar_danfe(self) -> None:
        notas = self._notas_xml_selecionadas()
        if not notas:
            return
        xml_paths = [nota.get("caminho_origem", "") for nota in notas]
        if any(not path or not Path(path).exists() for path in xml_paths):
            messagebox.showerror("Erro", "Um ou mais arquivos XML originais não estão disponíveis.")
            return
        numero = notas[0].get("numero_nf") or "nota"
        nome_inicial = f"DANFE_NFe_{numero}.pdf" if len(notas) == 1 else f"DANFEs_{len(notas)}_notas.pdf"
        output = filedialog.asksaveasfilename(
            title="Salvar DANFE em PDF",
            defaultextension=".pdf",
            filetypes=[("PDF", "*.pdf")],
            initialfile=nome_inicial,
        )
        if not output:
            return
        try:
            gerar_danfes_pdf(xml_paths, output)
            messagebox.showinfo("DANFE gerado", f"PDF salvo em:\n{output}")
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao gerar o DANFE:\n{exc}")

    def _imprimir_danfe(self) -> None:
        notas = self._notas_xml_selecionadas()
        if not notas:
            return
        xml_paths = [nota.get("caminho_origem", "") for nota in notas]
        if any(not path or not Path(path).exists() for path in xml_paths):
            messagebox.showerror("Erro", "Um ou mais arquivos XML originais não estão disponíveis.")
            return
        try:
            output = str(Path(tempfile.gettempdir()) / "DANFEs_impressao.pdf")
            gerar_danfes_pdf(xml_paths, output)
            os.startfile(output, "print")
            messagebox.showinfo("Impressão", "O DANFE foi enviado para a impressora padrão do Windows.")
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao imprimir o DANFE:\n{exc}")

    def _exportar_analise_excel(self) -> None:
        if not self.notas_xml:
            messagebox.showwarning("Aviso", "Importe pelo menos um XML para exportar a análise.")
            return

        output = filedialog.asksaveasfilename(
            title="Exportar Análise Excel",
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile=f"analise_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        )
        if not output:
            return

        try:
            dados = compute_analytics(self.notas_xml)
            gerar_analise_excel(output_path=output, dados=dados)
            messagebox.showinfo("Sucesso", f"Análise exportada em:\n{output}")
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao exportar análise:\n{exc}")

    def _atualizar_romaneio(self) -> None:
        if not self.notas_xml:
            messagebox.showwarning("Aviso", "Importe pelo menos um XML na aba Importar XML.")
            return
        unidade = self.var_unidade.get()
        self.itens_romaneio = aggregate_items(self.notas_xml, unidade)
        self._refresh_itens_tree()
        messagebox.showinfo("Sucesso", f"{len(self.itens_romaneio)} item(ns) no romaneio.")

    def _romaneio_dados(self) -> dict | None:
        if not self.itens_romaneio:
            self._atualizar_romaneio()
            if not self.itens_romaneio:
                return None
        return {
            "numero_romaneio": self.entry_numero.get().strip(),
            "data": self.entry_data.get().strip(),
            "operador": self.entry_operador.get().strip(),
            "itens": self.itens_romaneio,
            "logo_path": get_effective_logo_path(self.config_data),
        }

    def _gerar_pdf(self) -> None:
        dados = self._romaneio_dados()
        if not dados:
            return

        output = filedialog.asksaveasfilename(
            title="Salvar Romaneio PDF",
            defaultextension=".pdf",
            filetypes=[("PDF", "*.pdf")],
            initialfile=f"romaneio_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
        )
        if not output:
            return

        try:
            gerar_romaneio_pdf(output_path=output, **dados)
            messagebox.showinfo("Sucesso", f"Romaneio PDF gerado em:\n{output}")
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao gerar PDF:\n{exc}")

    def _gerar_excel(self) -> None:
        dados = self._romaneio_dados()
        if not dados:
            return

        output = filedialog.asksaveasfilename(
            title="Salvar Romaneio Excel",
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile=f"romaneio_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
        )
        if not output:
            return

        try:
            gerar_romaneio_excel(output_path=output, **dados)
            messagebox.showinfo("Sucesso", f"Romaneio Excel gerado em:\n{output}")
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao gerar Excel:\n{exc}")


def main() -> None:
    app = RomaneioApp()
    app.mainloop()


if __name__ == "__main__":
    main()
