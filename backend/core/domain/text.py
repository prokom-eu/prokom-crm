import re
import unicodedata


def plain_text(text: str) -> str:
    """Small letters without accents and signs, so two ways of writing one name are the same."""
    # why: "ł" is a letter of its own, so taking the accents away leaves it as it was.
    letters = unicodedata.normalize("NFKD", text.lower().replace("ł", "l"))
    without_accents = "".join(sign for sign in letters if not unicodedata.combining(sign))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", without_accents).split())
