def format_quantidade(value: str) -> str:
    text = str(value or "").strip()
    parts = text.split()
    if not parts:
        return ""
    try:
        num = float(parts[0].replace(",", "."))
        unit = " ".join(parts[1:]) if len(parts) > 1 else ""
        if num == int(num):
            formatted = str(int(num))
        else:
            formatted = f"{num:g}"
        return f"{formatted} {unit}".strip()
    except ValueError:
        return text
