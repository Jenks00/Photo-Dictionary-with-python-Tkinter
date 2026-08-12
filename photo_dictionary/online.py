"""Optional online lookups: definitions from the Free Dictionary API and a
matching photo from the Pexels API. Both are best-effort - callers should
treat OnlineLookupError as "couldn't find it" rather than a hard failure.
"""

from __future__ import annotations

import os

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:  # pragma: no cover - requests is optional; online features
    REQUESTS_AVAILABLE = False  # are simply unavailable without it.

DEFINITION_API = "https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
PEXELS_SEARCH_API = "https://api.pexels.com/v1/search"
PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "")
REQUEST_TIMEOUT = 6


class OnlineLookupError(Exception):
    """Raised when an online definition/image lookup can't be completed."""


def fetch_definition(word: str) -> str:
    """Return the first definition the Free Dictionary API has for word."""
    if not REQUESTS_AVAILABLE:
        raise OnlineLookupError(
            "Online lookups need the 'requests' package. Install it with: pip install requests"
        )
    try:
        response = requests.get(DEFINITION_API.format(word=word), timeout=REQUEST_TIMEOUT)
    except requests.RequestException as exc:
        raise OnlineLookupError(f"Couldn't reach the dictionary service: {exc}") from exc

    if response.status_code == 404:
        raise OnlineLookupError(f'No online definition found for "{word}".')
    if not response.ok:
        raise OnlineLookupError(f"Dictionary service returned an error ({response.status_code}).")

    try:
        data = response.json()
        meanings = data[0]["meanings"]
        definitions = []
        for meaning in meanings:
            part_of_speech = meaning.get("partOfSpeech", "")
            for definition in meaning.get("definitions", []):
                text = definition.get("definition", "").strip()
                if text:
                    prefix = f"({part_of_speech}) " if part_of_speech else ""
                    definitions.append(prefix + text)
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise OnlineLookupError("The dictionary service returned an unexpected response.") from exc

    if not definitions:
        raise OnlineLookupError(f'No online definition found for "{word}".')

    return "\n".join(definitions[:3])


def fetch_image_bytes(word: str) -> bytes:
    """Download a representative photo for word from Pexels."""
    if not REQUESTS_AVAILABLE:
        raise OnlineLookupError(
            "Online lookups need the 'requests' package. Install it with: pip install requests"
        )
    if not PEXELS_API_KEY:
        raise OnlineLookupError(
            "No Pexels API key configured. Set the PEXELS_API_KEY environment variable to enable photo lookups."
        )

    try:
        response = requests.get(
            PEXELS_SEARCH_API,
            headers={"Authorization": PEXELS_API_KEY},
            params={"query": word, "per_page": 1},
            timeout=REQUEST_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise OnlineLookupError(f"Couldn't reach the photo service: {exc}") from exc

    if not response.ok:
        raise OnlineLookupError(f"Photo service returned an error ({response.status_code}).")

    try:
        photos = response.json()["photos"]
        image_url = photos[0]["src"]["medium"]
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise OnlineLookupError(f'No photo found for "{word}".') from exc

    try:
        image_response = requests.get(image_url, timeout=REQUEST_TIMEOUT)
        image_response.raise_for_status()
    except requests.RequestException as exc:
        raise OnlineLookupError(f"Couldn't download the photo: {exc}") from exc

    return image_response.content
