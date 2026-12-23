import re


def phone(value: str) -> str:
    number = re.sub(r"[ ()-]", "", value)
    return number if re.fullmatch(r"\+[1-9][0-9]{7,14}", number) else ""


def name(value: str) -> str:
    value = " ".join(value.split())
    return value if 1 <= len(value) <= 60 and any(c.isalpha() for c in value) else ""
