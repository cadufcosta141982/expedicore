COLORS = {
    "sidebar": "#f7f7f7",
    "sidebar_hover": "#e9e9e9",
    "sidebar_active": "#e0ecff",
    "header": "#fafafa",
    "background": "#f3f3f3",
    "card": "#ffffff",
    "card_border": "#e5e5e5",
    "text_primary": "#1f1f1f",
    "text_secondary": "#5d5d5d",
    "text_muted": "#8a8a8a",
    "accent": "#0057e7",
    "accent_hover": "#0046bb",
    "success": "#63b900",
    "success_bg": "#ecfdf5",
    "warning": "#9d5d00",
    "warning_bg": "#fffbeb",
    "danger": "#c42b1c",
    "danger_bg": "#fef2f2",
    "table_header": "#f5f5f5",
    "table_row_alt": "#fafafa",
}

FONTS = {
    "title": ("Segoe UI Variable Display", 24, "bold"),
    "subtitle": ("Segoe UI Variable Text", 11),
    "section": ("Segoe UI Variable Text", 13, "bold"),
    "body": ("Segoe UI Variable Text", 11),
    "small": ("Segoe UI Variable Text", 10),
    "badge": ("Segoe UI", 10, "bold"),
    "nav": ("Segoe UI Variable Text", 11),
    "nav_active": ("Segoe UI Variable Text", 11, "bold"),
}


def apply_ttk_style() -> None:
    import tkinter.ttk as ttk

    style = ttk.Style()
    style.theme_use("clam")

    style.configure(
        "Professional.Treeview",
        background=COLORS["card"],
        foreground=COLORS["text_primary"],
        fieldbackground=COLORS["card"],
        rowheight=36,
        font=FONTS["body"],
        borderwidth=0,
    )
    style.configure(
        "Professional.Treeview.Heading",
        background=COLORS["table_header"],
        foreground=COLORS["text_primary"],
        font=("Segoe UI", 10, "bold"),
        relief="flat",
        padding=(10, 8),
    )
    style.map(
        "Professional.Treeview",
        background=[("selected", "#cce4f7")],
        foreground=[("selected", COLORS["text_primary"])],
    )
    style.map(
        "Professional.Treeview.Heading",
        background=[("active", "#e9e9e9")],
    )
