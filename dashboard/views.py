import logging

from django.shortcuts import render

from dashboard.services import codeforces_service, github_service, groq_service
from dashboard.services.live_data import load_live_data

logger = logging.getLogger(__name__)

# ── Profile picture ────────────────────────────────────────────────────────────
PROFILE_PIC = "profile.jpg"

# ── Tagline ────────────────────────────────────────────────────────────────────
TAGLINE = "CSE undergrad · Dhaka · AI / ML Research"

# ── Languages & skills ─────────────────────────────────────────────────────────
LANGUAGES = {
    "fluent": ["Bangla", "English"],
    "working_on": ["French"],
    "programming": ["C++", "Python"],
}

# ── Social links ───────────────────────────────────────────────────────────────
# Shown in this order in the hero section.
SOCIAL_LINKS = [
    {
        "platform": "Instagram",
        "url": "https://www.instagram.com/ryoqrieger",
        "fa_icon": "fa-brands fa-instagram",
        "label": "ryoqrieger",
    },
    {
        "platform": "X",
        "url": "https://x.com/ryoqrieger",
        "fa_icon": "fa-brands fa-x-twitter",
        "label": "ryoqrieger",
    },
    {
        "platform": "LinkedIn",
        "url": "https://www.linkedin.com/in/ryoqrieger",
        "fa_icon": "fa-brands fa-linkedin",
        "label": "ryoqrieger",
    },
    {
        "platform": "ResearchGate",
        "url": "https://www.researchgate.net/profile/Farhan-Shahid-5",
        "fa_icon": "fa-brands fa-researchgate",
        "label": "Farhan Shahid",
    },
    {
        "platform": "GitHub",
        "url": "https://github.com/ryoqrieger",
        "fa_icon": "fa-brands fa-github",
        "label": "ryoqrieger",
    },
    {
        "platform": "YouTube",
        "url": "https://www.youtube.com/@ryoqrieger",
        "fa_icon": "fa-brands fa-youtube",
        "label": "@ryoqrieger",
    },
    {
        "platform": "Twitch",
        "url": "https://www.twitch.tv/ryoqrieger",
        "fa_icon": "fa-brands fa-twitch",
        "label": "ryoqrieger",
    },
]

# ── GitHub repositories ────────────────────────────────────────────────────────
GITHUB_USERNAME = "ryoqrieger"
GITHUB_PROFILE_URL = "https://github.com/ryoqrieger"
GITHUB_CHART_URL = "https://ghchart.rshah.org/ryoqrieger"

GITHUB_REPOS = [
    {
        "name": "CamNorm-ReID",
        "stamp": "research",
        "vibe": "teaching cameras that it's still the same guy.",
        "description": "Camera-Normalised Person Re-Identification with Pose-Diverse Frames.",
        "url": "https://github.com/ryoqrieger/CamNorm-ReID",
    },
    {
        "name": "Mental-Health-Assessment",
        "stamp": "research",
        "vibe": "machine learning for student mental health.",
        "description": "Machine Learning-Based Mental Health Status Classification Among Bangladeshi University Students Using Combined Psychometric Scales.",
        "url": "https://github.com/ryoqrieger/Mental-Health-Assessment",
    },
    {
        "name": "Baymax",
        "stamp": "live",
        "vibe": "mental health tracking for uni students.",
        "description": "A Mental Health Tracking System Built for University Students.",
        "url": "https://github.com/ryoqrieger/Baymax",
    },
    {
        "name": "CityConnect",
        "stamp": "building",
        "vibe": "finding your people, nearby.",
        "description": "A Community-Driven Social Platform Connecting People by Shared Interests, Location, and Local Events.",
        "url": "https://github.com/ryoqrieger/CityConnect",
    },
]

# ── Codeforces ─────────────────────────────────────────────────────────────────
CODEFORCES = {
    "username": "ryoqrieger",
    "profile_url": "https://codeforces.com/profile/ryoqrieger",
}

# ── Spotify ────────────────────────────────────────────────────────────────────
SPOTIFY = {
    "profile_url": "https://open.spotify.com/user/31njm56gpc6j7cmilsthjrj3hwzi",
    "playlist_embed_url": "https://open.spotify.com/embed/playlist/0e3Ugs2J3MBsURVKdRst54",
    "artists": [
        {
            "name": "Adele",
            "url": "https://open.spotify.com/artist/4dpARuHxo51G3z768sgnrY",
            "image_filename": "adele.jpg",
        },
        {
            "name": "Joji",
            "url": "https://open.spotify.com/artist/3MZsBdqDrRTJihTHQrO6Dq",
            "image_filename": "joji.jpg",
        },
        {
            "name": "Kendrick Lamar",
            "url": "https://open.spotify.com/artist/2YZyLoL8N0Wb9xBt1NhZWg",
            "image_filename": "kendricklamar.jpg",
        },
        {
            "name": "Kanye West",
            "url": "https://open.spotify.com/artist/5K4W6rqBFWDnAN6FQUkS6x",
            "image_filename": "kanye_west.jpg",
        },
    ],
}

# ── YouTube ────────────────────────────────────────────────────────────────────
YOUTUBE = {
    "own_channel_url": "https://www.youtube.com/@ryoqrieger/",
    "favourites": [
        {
            "name": "PewDiePie",
            "url": "https://www.youtube.com/@PewDiePie",
            "image_filename": "pewdiepie.jpg",
            "initials": "PD",
        },
        {
            "name": "Simone Giertz",
            "url": "https://www.youtube.com/@simonegiertz",
            "image_filename": "simone_giertz.jpg",
            "initials": "SG",
        },
        {
            "name": "Sidemen",
            "url": "https://www.youtube.com/@Sidemen",
            "image_filename": "sidemen.jpg",
            "initials": "SD",
        },
        {
            "name": "Future Canoe",
            "url": "https://www.youtube.com/@FutureCanoe",
            "image_filename": "future_canoe.jpg",
            "initials": "FC",
        },
    ],
}

# ── Letterboxd ─────────────────────────────────────────────────────────────────
LETTERBOXD = {
    "profile_url": "https://letterboxd.com/ryoqrieger/",
    "films": [
        {
            "title": "Amélie",
            "year": 2001,
            "film_url": "https://letterboxd.com/film/amelie/",
            "poster_filename": "amelie.jpg",
        },
        {
            "title": "Sentimental Value",
            "year": 2025,
            "film_url": "https://letterboxd.com/film/sentimental-value-2025/",
            "poster_filename": "sentimental_value.jpg",
        },
        {
            "title": "Jojo Rabbit",
            "year": 2019,
            "film_url": "https://letterboxd.com/film/jojo-rabbit/",
            "poster_filename": "jojo_rabbit.jpg",
        },
        {
            "title": "Everything Everywhere All at Once",
            "year": 2022,
            "film_url": "https://letterboxd.com/film/everything-everywhere-all-at-once/",
            "poster_filename": "eeaao.jpg",
        },
    ],
}


# ── Goodreads ──────────────────────────────────────────────────────────────────
# Currently reading. Covers go in static/dashboard/img/books/.
GOODREADS = {
    "profile_url": "https://www.goodreads.com/ryoqrieger",
    "books": [
        {"title": "Crime and Punishment", "author": "Fyodor Dostoevsky",
         "cover_filename": "crime_and_punishment.jpg",
         "url": "https://www.goodreads.com/book/show/7144.Crime_and_Punishment"},
        {"title": "Absolute Batman: Devil's Workshop", "author": "Scott Snyder",
         "cover_filename": "absolute_batman.jpg",
         "url": "https://www.goodreads.com/book/show/250487130-absolute-batman-vol-3"},
    ],
}

# ── Lore (the story timeline) ──────────────────────────────────────────────────
# One line each, oldest first. Edit the order or wording freely.
LORE = [
    {"tag": "the start", "line": "Signed up for CSE at North South University."},
    {"tag": "humbling era", "line": "Met Codeforces. It did not go easy."},
    {"tag": "research arc", "line": "Pointed machine learning at student mental health."},
    {"tag": "builder mode", "line": "Turned ideas into Baymax and CityConnect."},
    {"tag": "right now", "line": "Teaching cameras to recognise the same person twice."},
    {"tag": "side quest", "line": "Learning French. Bonjour, I guess."},
]


# ── Bio rotator: projects and interests take turns ─────────────────────────────
def build_now_items():
    projects = [
        {"label": "currently building", "title": r["name"], "url": r["url"], "line": r["vibe"]}
        for r in GITHUB_REPOS
    ]
    interests = [
        {"label": "currently reading", "title": " + ".join(b["title"] for b in GOODREADS["books"]),
         "url": GOODREADS["profile_url"], "links": GOODREADS["books"], "line": "one heavy classic, one dark knight."},
        {"label": "on repeat", "title": ", ".join(a["name"] for a in SPOTIFY["artists"]),
         "url": SPOTIFY["profile_url"], "line": "the debugging soundtrack."},
        {"label": "watching", "title": ", ".join(c["name"] for c in YOUTUBE["favourites"]),
         "url": "#into", "line": "good company between experiments."},
        {"label": "comfort rewatch", "title": ", ".join(f["title"] for f in LETTERBOXD["films"]),
         "url": LETTERBOXD["profile_url"], "line": "four films worth returning to."},
        {"label": "learning", "title": "French",
         "url": "#lore", "line": "two languages weren't enough."},
    ]
    # Alternate project / interest; the extra interest goes last.
    mixed = [item for pair in zip(projects, interests) for item in pair]
    return mixed + interests[len(projects):]


# ── The view ───────────────────────────────────────────────────────────────────
def index(request):
    repo_full_names = [f"{GITHUB_USERNAME}/{repo['name']}" for repo in GITHUB_REPOS]

    # Bio + GitHub stats + Codeforces stats, fetched in parallel and cached.
    # (See dashboard/services/live_data.py for how this works.)
    try:
        live = load_live_data(repo_full_names, CODEFORCES["username"])
    except Exception as exc:
        logger.error("load_live_data() raised unexpectedly: %s", exc)
        live = {
            "bio": groq_service.FALLBACK_BIO,
            "repos": {},
            "codeforces": dict(codeforces_service.DEFAULT_STATS),
        }

    github_repos = []
    for repo in GITHUB_REPOS:
        full_name = f"{GITHUB_USERNAME}/{repo['name']}"
        stats = live["repos"].get(full_name, github_service.DEFAULT_REPO_DATA)
        github_repos.append({**repo, **stats})

    codeforces = {**CODEFORCES, **live["codeforces"]}

    context = {
        "profile_pic": PROFILE_PIC,
        "tagline": TAGLINE,
        "languages": LANGUAGES,
        "bio": live["bio"],
        "now_items": build_now_items(),
        "lore": LORE,
        "social_links": SOCIAL_LINKS,
        "github_repos": github_repos,
        "github_username": GITHUB_USERNAME,
        "github_profile_url": GITHUB_PROFILE_URL,
        "github_chart_url": GITHUB_CHART_URL,
        "codeforces": codeforces,
        "spotify": SPOTIFY,
        "youtube": YOUTUBE,
        "letterboxd": LETTERBOXD,
        "goodreads": GOODREADS,
    }

    return render(request, "dashboard/index.html", context)