from core.domain.text import plain_text

# Beginnings of words, so "zakupu" and "marża" in every form are caught as well.
_OURS = ("zakup", "hurtown", "dostawc", "koszt", "marz", "narzut", "zysk")


def says_what_is_ours(name: str) -> bool:
    """A column of a price list from a supplier that got into the parameters of a product."""
    return any(word.startswith(_OURS) for word in plain_text(name).split())
