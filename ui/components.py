import customtkinter as ctk

from ui.theme import COLORS, FONTS


class Card(ctk.CTkFrame):
    def __init__(self, master, title: str, subtitle: str = "", icon: str = "", **kwargs):
        super().__init__(
            master,
            fg_color=COLORS["card"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["card_border"],
            **kwargs,
        )

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(18, 6))

        if icon:
            ctk.CTkLabel(
                header,
                text=icon,
                font=("Segoe UI Emoji", 18),
                text_color=COLORS["accent"],
            ).pack(side="left", padx=(0, 10))

        text_frame = ctk.CTkFrame(header, fg_color="transparent")
        text_frame.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            text_frame,
            text=title,
            font=FONTS["section"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(anchor="w")

        if subtitle:
            ctk.CTkLabel(
                text_frame,
                text=subtitle,
                font=FONTS["small"],
                text_color=COLORS["text_secondary"],
                anchor="w",
            ).pack(anchor="w", pady=(2, 0))

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=20, pady=(8, 18))


class StatBadge(ctk.CTkFrame):
    def __init__(self, master, label: str, value: str, color: str = COLORS["accent"], **kwargs):
        super().__init__(
            master,
            fg_color=COLORS["card"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["card_border"],
            **kwargs,
        )

        ctk.CTkLabel(
            self,
            text=label,
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", padx=16, pady=(12, 0))

        self.value_label = ctk.CTkLabel(
            self,
            text=value,
            font=("Segoe UI Variable Display", 19, "bold"),
            text_color=color,
        )
        self.value_label.pack(anchor="w", padx=16, pady=(3, 13))

    def set_value(self, value: str, color: str | None = None) -> None:
        self.value_label.configure(text=value)
        if color:
            self.value_label.configure(text_color=color)


class ActionButton(ctk.CTkButton):
    def __init__(self, master, text: str, command=None, style: str = "primary", **kwargs):
        styles = {
            "primary": (COLORS["accent"], COLORS["accent_hover"], "#ffffff"),
            "secondary": ("#ffffff", "#f0f0f0", COLORS["text_primary"]),
            "danger": (COLORS["danger"], "#b91c1c", "#ffffff"),
            "success": (COLORS["success"], "#047857", "#ffffff"),
            "neutral": ("#607d7b", "#506b69", "#ffffff"),
            "dark": ("#285b59", "#204947", "#ffffff"),
        }
        fg, hover, text_color = styles.get(style, styles["primary"])
        height = kwargs.pop("height", 36)
        font = kwargs.pop("font", FONTS["body"])

        super().__init__(
            master,
            text=text,
            command=command,
            font=font,
            fg_color=fg,
            hover_color=hover,
            text_color=text_color,
            corner_radius=6,
            height=height,
            border_width=1 if style == "secondary" else 0,
            border_color=COLORS["card_border"],
            **kwargs,
        )


class NavButton(ctk.CTkButton):
    def __init__(self, master, text: str, icon: str, command=None, **kwargs):
        super().__init__(
            master,
            text=f" {icon}   {text}",
            command=command,
            font=FONTS["nav"],
            fg_color="transparent",
            hover_color=COLORS["sidebar_hover"],
            text_color=COLORS["text_primary"],
            anchor="w",
            height=42,
            corner_radius=6,
            **kwargs,
        )
        self._active = False

    def set_active(self, active: bool) -> None:
        self._active = active
        if active:
            self.configure(
                fg_color=COLORS["sidebar_active"],
                text_color=COLORS["accent"],
                font=FONTS["nav_active"],
            )
        else:
            self.configure(
                fg_color="transparent",
                text_color=COLORS["text_primary"],
                font=FONTS["nav"],
            )
