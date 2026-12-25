"""Song names: casing, file names that FAT accepts, and keys to compare songs."""

import re
import unicodedata
from pathlib import PurePath

SMALL_WORDS = frozenset(
    """
    a an the of in on at to for and or but nor by with from as vs via de da do das dos e o os
    em no na nos nas um uma com por pra para ao aos ga wa wo ni mo ka ya y el la los las del
    """.split()
)
ACRONYMS = frozenset(
    """
    AC/DC N.I.B. T.N.T. KKK DJ TV USA UK OST MC II III IV VI VII VIII IX XI XII OP ED TNT DNA
    OK MTV AKIRA BTS NY LA ABC HQ HD NIB EDM
    """.split()
)
FIXED_WORDS = {"JOJO": "JoJo"}
MAX_FILE_NAME = 255  # Bytes on Linux. A Japanese character has three.
WINDOWS_RESERVED = re.compile(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", re.IGNORECASE)
BRACKETS = re.compile(r"(\([^)]*\)|\[[^\]]*\]|～[^～]*～|~[^~]*~)")
SAME_RECORDING = re.compile(
    r"\s*(?:[(\[][^)\]]*\b(?:remaster(?:ed)?|feat\.?|ft\.?)\b[^)\]]*[)\]]"
    r"|-\s[^-]*\bremaster(?:ed)?\b.*$)",
    re.IGNORECASE,
)
# Spaces are required, so AC/DC (AC_DC in a file name) stays one artist.
ARTIST_SEPARATOR = re.compile(r",\s+|\s+[/_&]\s+|\s+(?:feat|ft)\.?\s+", re.IGNORECASE)


def _latin_letters(text):
    return [ch for ch in text if ch.isalpha() and ord(ch) < 0x250]


def _capitalize(word):
    for i, ch in enumerate(word):
        if ch.isalpha():
            return word[:i] + ch.upper() + word[i + 1 :]
    return word


def _normalize_word(word, at_edge, from_caps):
    core = re.sub(r"[^\w/.+]", "", word)
    if core in FIXED_WORDS:
        return word.replace(core, FIXED_WORDS[core])
    if core in ACRONYMS or re.search(r"\w\.\w", core) or re.search(r"\d", core):
        return word
    if not _latin_letters(word):
        return word
    if from_caps:
        word = word.lower()
    if word != word.lower() or (not at_edge and core.lower() in SMALL_WORDS):
        return word
    return "-".join(_capitalize(part) for part in word.split("-"))


def title_case(text):
    """Capitalize a title. Mixed-case words, acronyms and non-Latin text stay as they are."""
    parts = []
    for part in BRACKETS.split(text):
        letters = _latin_letters(part)
        from_caps = len(letters) >= 4 and all(ch.isupper() for ch in letters)
        words = part.split(" ")
        real = [i for i, word in enumerate(words) if re.search(r"\w", word)]
        for i in real:
            words[i] = _normalize_word(words[i], i in (real[0], real[-1]), from_caps)
        parts.append(" ".join(words))
    return "".join(parts)


def file_name(text, max_bytes=240):
    """Make text safe as one file or folder name on FAT and Windows."""
    text = re.sub(r'[/\\:*?"<>|\x00-\x1f]', "_", text)[:100]
    text = text.encode()[:max_bytes].decode(errors="ignore").strip().rstrip(". ")
    if WINDOWS_RESERVED.fullmatch(text):
        text = "_" + text
    return text or "_"


def song_path(artist, album, title):
    """Where a song is inside a music folder. `names_in` does the opposite."""
    artist = file_name(artist, max_bytes=120)
    title = file_name(title, MAX_FILE_NAME - len(f"{artist} - .part".encode()))
    return f"{artist}/{file_name(album)}/{artist} - {title}.m4a"


def names_in(path):
    """Artist and title of a song file. Older files have NN - Title.m4a as the name."""
    path = PurePath(path)
    artist = path.parent.parent.name
    prefix = f"{artist} - "
    # FAT and Windows keep the folder QUEEN when a song of Queen arrives.
    if path.stem[: len(prefix)].casefold() == prefix.casefold():
        return artist, path.stem[len(prefix) :]
    return artist, re.sub(r"^\d+ - ", "", path.stem)


def names_on_player(path):
    """Artist and title of any song of the player, also one that another program copied."""
    path = PurePath(path)
    if len(path.parts) == 3:
        return names_in(path)
    name = re.sub(r"^\d+ ?[-.] ", "", path.stem)  # Number of the track in the album.
    artist, dash, title = name.partition(" - ")
    return (artist, title) if dash else (path.parent.name, name)


def key(text):
    """Letters and digits only, without the words that do not change the recording."""
    return plain(SAME_RECORDING.sub("", text))


def plain(text):
    """Letters and digits only, in any script, so spelling differences do not matter."""
    text = unicodedata.normalize("NFKD", text.casefold())
    # Only Latin accents are dropped: in Japanese the marks change the letter.
    text = unicodedata.normalize("NFC", re.sub(r"[\u0300-\u036f]", "", text))
    return "".join(ch for ch in text if ch.isalnum())


def song_keys(artist, title):
    """One (artist, title) key per artist, because sources disagree on the list of artists."""
    artists = [artist, *ARTIST_SEPARATOR.split(artist)]
    return {(key(name), key(title)) for name in artists if key(name)}
