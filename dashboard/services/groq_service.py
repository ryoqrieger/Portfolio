import logging

from django.conf import settings

logger = logging.getLogger(__name__)

# Network limit for the Groq call. Kept short so a slow AI can never make the
# whole page hang; if it's too slow we simply show the last bio we had.
GROQ_TIMEOUT_SECONDS = 8

# ── Fallback bio ───────────────────────────────────────────────────────────────
# Used when GROQ is unavailable or the API key isn't set. Stanzas are separated
# by a blank line; the page turns line breaks into <br> and blank lines into paragraphs.

FALLBACK_BIO = """Who am I?
You sure you want to know?

I'm Farhan. A CSE undergraduate at North South University, Dhaka. Not exactly the guy anyone notices in a crowd.

But I got hooked on one question: how do you teach a machine to understand people? It's the space between artificial intelligence and human experience, and I can't stop poking at it.

So I built mental health tools for students. A research project. A community platform. And now a model that spots one person across different cameras. Funny thing is, I'm still working out who I am.

Somewhere along the way I picked up Codeforces. It keeps me humble. I'm aiming for AI research, one problem at a time, even the ones where the answer isn't obvious.

I speak Bangla and English. French is next, because apparently two languages weren't enough.

When I'm not coding, I'm probably watching YouTubers. PewDiePie, Simone Giertz, the Sidemen, Future Canoe. Research, apparently.

And when the code gets frustrating, there's always Adele or Joji playing in the background."""

# ── GROQ prompt ────────────────────────────────────────────────────────────────
# This is the instruction we send to the model.
# It tells the model exactly what tone, length, and content to use.

BIO_PROMPT = """Write a personal bio for Farhan Shahid (handle: ryoqrieger), a CSE undergraduate at North South University in Dhaka, Bangladesh, as a first-person movie voice-over in the spirit of Tobey Maguire's Spider-Man narration: a regular, slightly awkward guy confiding in the audience, wry and humble, with real heart underneath.

Length — this is strict:
- 140 to 165 words in total. Never fewer than 130 and never more than 180.
- Six or seven short stanzas, separated by a blank line. A line break inside a stanza is fine.

The Spider-Man voice-over feel (this matters most):
- Open with "Who am I?" and then talk straight to the reader: "You sure you want to know?" style hooks and teases, like he is about to tell you something he is half-embarrassed to admit.
- He thinks of himself as an ordinary guy, not the one anyone notices. Gentle self-deprecation. Dry, understated humour, never jokey or loud.
- Short, conversational sentences and fragments, like someone talking, not writing. Contractions everywhere.
- One sincere turn in the middle where the humour drops and you feel what he actually cares about.
- No forced metaphors, no "symphony", no "tapestry", no "passionate about", no corporate tone, no superhero references or powers.
- Plain text only: no markdown, no asterisks, no headings, no quotation marks around the whole thing.
- Do NOT end by stating his name, and do NOT end with a line like "I'm still figuring out the rest" — that is a cliché. End on the last small, concrete detail (the music), quietly, with no big closing line.

Shape:
1. "Who am I?" then a direct-address hook to the reader.
2. His name, degree and university, plus a wry line about being the guy nobody notices.
3. The one question that hooked him (how do you teach a machine to understand people) and the space between artificial intelligence and human experience.
4. What he has built (mental health tools for students, a research project, a community platform) and the irony of now teaching a machine to recognise a person across cameras while he is still working out who he is.
5. Codeforces (it keeps him humble) and his goal of AI/ML research, one problem at a time.
6. Languages: Bangla and English, French next, with a wry line about two languages not being enough.
7. A short, wry line about the YouTubers he watches (name them).
8. Last, a quiet line about Adele or Joji playing when the code gets frustrating. That is the end of the piece.

Facts you may use (blend them, do NOT make a list):
- Main ambition: AI/ML research
- His four GitHub projects:
  1. CamNorm-ReID — person re-identification: recognising the same person across different cameras, using camera normalisation and pose-diverse frames
  2. Mental Health Assessment — a research project that uses machine learning to classify mental health status among Bangladeshi university students from standard psychometric scales
  3. Baymax — a mental health tracking system for university students
  4. CityConnect — a community-driven social platform that connects people by shared interests, location, and local events
- Codeforces: a discipline he is developing, not his identity
- Languages: fluent in Bangla and English, currently learning French
- YouTubers he is obsessed with: PewDiePie, Simone Giertz, Sidemen, Future Canoe
- Music: Adele, Joji, Kendrick Lamar, Kanye West
- Home: Dhaka

Use British spelling (recognise, colour). Do not invent facts, awards, jobs or numbers.

Style reference (same voice, rhythm and length; write a fresh version, do not copy sentences):
Who am I?
You sure you want to know?

I'm Farhan. A CSE undergraduate at North South University, Dhaka. Not exactly the guy anyone notices in a crowd.

But I got hooked on one question: how do you teach a machine to understand people? It's the space between artificial intelligence and human experience, and I can't stop poking at it.

So I built mental health tools for students. A research project. A community platform. And now a model that spots one person across different cameras. Funny thing is, I'm still working out who I am.

Somewhere along the way I picked up Codeforces. It keeps me humble. I'm aiming for AI research, one problem at a time, even the ones where the answer isn't obvious.

I speak Bangla and English. French is next, because apparently two languages weren't enough.

When I'm not coding, I'm probably watching YouTubers. PewDiePie, Simone Giertz, the Sidemen, Future Canoe. Research, apparently.

And when the code gets frustrating, there's always Adele or Joji playing in the background.

Output only the monologue. No title, no preamble, no label."""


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

    if latest is None:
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
                    "a reflective, cinematic first-person bio for his fun, not-so-serious portfolio website. Follow the user's "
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