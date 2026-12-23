from bot import texts as t
from bot.keyboards.user import Rows, nav


def information(action: str) -> tuple[str, Rows]:
    if action == "contact":
        return t.FIND, t.LINKS + nav()
    if action == "faq":
        return t.QUESTIONS, [[(q, f"answer:{i}")] for i, (q, _) in enumerate(t.FAQ)] + nav()
    if action.startswith("answer:"):
        return t.FAQ[int(action.split(":")[1])][1], nav("faq")
    return (t.HOME if action == "home" else t.UNKNOWN), t.MENU
