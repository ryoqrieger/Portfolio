import logging

from django.conf import settings

logger = logging.getLogger(__name__)

# Network limit for the Groq call. Kept short so a slow AI can never make the
# whole page hang; if it's too slow we simply show the last bio we had.
GROQ_TIMEOUT_SECONDS = 8

# ── Fallback bio ───────────────────────────────────────────────────────────────
# Used when GROQ is unavailable or the API key isn't set. Stanzas are separated
# by a blank line; the page turns line breaks into <br> and blank lines into paragraphs.

# Anything longer than this is not shown.
BIO_MAX_WORDS = 35

FALLBACK_BIO = f"""Who am I?
I look at the people around me and see problems AI could help solve.
So I build. From Dhaka, for them."""

BIO_PROMPT = f"""Write a short first-person bio for Farhan, a CSE undergraduate at North South University in Dhaka who is into AI/ML research.

Rules:
- 20 to 30 words. Never more than 35.
- Three short lines. First line is exactly: Who am I?
- Cool and catchy. The idea: he pays attention to the people around him and works out how AI/ML can help them.
- Show that through what he does, not by describing his character.
- Do not list or name his projects (the page shows those separately).
- No emojis, no hashtags, no markdown, no quotation marks. Do not end with his name.
- Do not invent facts.

Style reference (same length and tone, write a fresh one):
{FALLBACK_BIO}

Output only the bio."""


def is_short_enough(text: str) -> bool:
    return len(text.split()) <= BIO_MAX_WORDS


# ── Cache access (touches the database — call from the main thread) ────────────

def get_cached_bio():
    """
    Returns (fresh_bio, stale_bio).

    - fresh_bio: the cached bio if it is younger than 24 hours, else None.
    - stale_bio: the newest cached bio regardless of age, else None
                 (used as a fallback if the AI is unreachable).
    A database problem is treated as "nothing cached", never as a crash.
    """
    from dashboard.models import BioCacheEntry

    try:
        latest = BioCacheEntry.objects.first()
    except Exception as exc:
        logger.warning("Could not query bio cache: %s", exc)
        return None, None

    if latest is None or not is_short_enough(latest.bio_text):
        return None, None
    return (latest.bio_text if latest.is_fresh else None), latest.bio_text


def save_bio(bio_text: str) -> None:
    """Replaces the cached bio with a new one (table always holds one row)."""
    from dashboard.models import BioCacheEntry

    try:
        BioCacheEntry.objects.all().delete()
        BioCacheEntry.objects.create(bio_text=bio_text)
        logger.info("Bio refreshed from GROQ and saved to cache.")
    except Exception as exc:
        logger.warning("Could not save bio to cache: %s", exc)


# ── Network access (NO database — safe to run in a background thread) ─────────

def bio_fetch_enabled() -> bool:
    """True if a GROQ API key is configured."""
    return bool(settings.GROQ_API_KEY)


def fetch_bio() -> str:
    """
    Asks GROQ to write a fresh bio and returns the text.
    Raises an exception if anything goes wrong; the caller decides the fallback.
    """
    from groq import Groq  # type: ignore

    client = Groq(api_key=settings.GROQ_API_KEY, timeout=GROQ_TIMEOUT_SECONDS, max_retries=0)

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a creative writer helping a young engineer write "
                    "a very short, catchy first-person bio for his fun, not-so-serious portfolio website. Follow the user's "
                    "instructions exactly regarding tone, length, and content."
                ),
            },
            {
                "role": "user",
                "content": BIO_PROMPT,
            },
        ],
        max_tokens=900,
        temperature=.70,
        reasoning_effort="low",
    )

    bio_text = (response.choices[0].message.content or "").strip()
    if not bio_text:
        raise ValueError("GROQ returned an empty response.")
    if not is_short_enough(bio_text):
        raise ValueError("GROQ returned a bio that is too long.")
    return bio_text


# ── Simple one-call version (sequential; the page uses live_data.py instead) ──

def get_bio() -> str:
    """
    Returns the bio: fresh cache -> new AI bio -> stale cache -> FALLBACK_BIO.
    """
    fresh, stale = get_cached_bio()
    if fresh:
        return fresh

    if bio_fetch_enabled():
        try:
            bio_text = fetch_bio()
            save_bio(bio_text)
            return bio_text
        except Exception as exc:
            logger.error("GROQ API call failed: %s — using fallback.", exc)
    else:
        logger.warning("GROQ_API_KEY not set — using fallback bio.")

    return stale or FALLBACK_BIO