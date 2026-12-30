# Portfolio

Built with Django, PostgreSQL (Neon), Vercel, the Groq API and Chart.js.

## What even is this?

This is my personal site: **one page** that shows what I'm building and what I'm into.

But it's not a boring static page. Lowkey, a lot is happening behind the scenes:

- The **bio is a tiny AI-written caption** (Groq) that refreshes itself every day.
- A card under it **rotates between projects and interests**, so both get screen time.
- **Three vibes** (vanilla, matcha, midnight), a scrolling ticker, a draggable spider sticker and a lore timeline.
- My **GitHub repos** show live star counts and languages.
- My **Codeforces** stats, rating graph, and a 26-week submission heatmap are pulled in real time.
- My **Spotify, YouTube, Letterboxd and Goodreads** faves sit under "what I'm into".
- If *every* outside service dies at once, the page **still loads**. No 500 errors. No cap.

## What's on the page

| Section | What you get |
|---|---|
| Hero | Name, handle, tagline, profile pic, a draggable sticker, the short AI bio, the rotating projects-and-interests card, language chips, and social links (Instagram, X, LinkedIn, ResearchGate, GitHub, YouTube, Twitch) |
| Ticker | A tilted scrolling strip of what I'm about |
| What I'm building | 4 repo cards with a status stamp (research, live or building) plus live star count and language, my GitHub contribution chart, and a Codeforces card (rating, max rating, rank, problems solved, rating history line chart, submission heatmap) |
| What I'm into | A bento grid: Spotify artists and an embedded playlist, YouTubers I'm obsessed with, 4 films I keep rewatching, and the books I am currently reading (Goodreads) |
| Lore | A short timeline of how I got here |
| Footer | Built-with line and a link to this repo |

The default look is Vanilla Gold with dark ink, coral hovers, handwritten-style headings and clean Inter body text. There is no heavy frontend framework.

## The fun stuff

| Thing | How it works |
|---|---|
| Rotating card | Alternates project and interest every 3 seconds, pauses on hover or focus, and has a "next" button |
| Vibe switcher | Swaps the CSS colour tokens between vanilla, matcha and midnight, remembers the pick in `localStorage`, and redraws the rating chart to match |
| Spider sticker | Drag it around with a mouse or finger (pointer events, no library) |
| Ticker | Pure CSS loop that pauses on hover |
| Project stamps and lore | Plain lists in `views.py`, so they are easy to edit |

## Architecture

The whole thing is a small **Django** app: one view, one template, three service modules, and a Postgres cache. The big idea: **visitors never wait on a slow API.** Everything external gets fetched in parallel, cached, and has a fallback.

### The big picture

```mermaid
flowchart LR
    V([visitor]) -->|GET /| VERCEL[Vercel<br/>Django function]
    VERCEL --> VIEW[views.index]
    VIEW --> LIVE[live_data.load_live_data]

    LIVE <-->|read / write cache| DB[(Neon Postgres)]

    LIVE -.->|parallel threads| GH[GitHub REST API]
    LIVE -.->|parallel threads| CF[Codeforces API]
    LIVE -.->|parallel threads| GQ[Groq API<br/>AI bio]

    VIEW --> TPL[Django template]
    TPL --> HTML[HTML + CSS]
    HTML --> JS[widgets.js + Chart.js]
    JS --> V
```

### What happens when someone opens the page

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser
    participant D as Django view
    participant L as live_data
    participant C as Postgres cache
    participant X as GitHub / Codeforces / Groq

    B->>D: GET /
    D->>L: load_live_data(repos, handle)
    L->>C: what's still fresh?
    C-->>L: fresh / stale / nothing
    Note over L,X: only the stale stuff gets fetched,<br/>all at once, capped at 9 seconds
    L->>X: parallel requests (threads)
    X-->>L: answers (or timeouts)
    L->>C: save the new results
    L-->>D: bio + repos + codeforces
    D-->>B: rendered page
    B->>B: widgets.js draws the rating chart + heatmap
```

### The 3-step flow in `live_data.py`

1. **Check the cache** (main thread). Fresh data means zero network calls, so this is the fastest path and the page is instant.
2. **Fetch only what's stale**, all at once in a `ThreadPoolExecutor` (up to 8 workers). The whole step is capped at **9 seconds** so a slow API can never take the page down, and each request also has its own short timeout.
3. **Save and fall back** (main thread again, because DB connections are per-thread). Anything that failed uses the last cached copy, then a built-in default.

### The fallback chain (it's giving "never crashes")

| Thing | 1st choice | 2nd | 3rd | Last resort |
|---|---|---|---|---|
| Bio | fresh cache (under 24h) | new AI bio | old cached bio | hand-written fallback bio |
| Repo stats | fresh cache (under 1h) | new GitHub data | old cached data | hide the star badge |
| Codeforces | fresh cache (under 1h) | new Codeforces data | old cached data | show "—" |

> **Small flex:** unknown numbers are stored as `None`, not `0`. So if GitHub is down you don't get a fake "0 stars", the badge just disappears. Same idea for Codeforces showing "—" instead of a lie.

### Data model

Three tiny cache tables. No user data, no accounts, nothing creepy.

| Model | Holds | Refresh |
|---|---|---|
| `BioCacheEntry` | the AI-written bio (always 1 row) | every 24h |
| `GitHubRepoCacheEntry` | stars and primary language, one row per repo | every 1h (configurable) |
| `CodeforcesCacheEntry` | rating, max rating, rank, solved count, rating history, heatmap data (JSON) | every 1h (configurable) |

All three are registered in the Django admin, so I can check when stuff last refreshed or delete a row to force a fresh fetch.

### The services

#### `github_service`

- Hits GitHub's REST API for each repo. No token needed: the unauthenticated limit is plenty because of the 1h cache.
- Grabs `stargazers_count` and the primary language.
- Short 4-second timeout, and results are cached per repo so each one goes stale independently.

#### `codeforces_service`

- Three Codeforces API calls, run in parallel: user info (rating, max rating, rank), rating history, and the full submission list.
- Counts **all-time solved problems** (unique problems with an accepted verdict) from the full submission history.
- Builds a **26-week heatmap**: exactly 26 columns, Sunday to Saturday, days counted in the site's own timezone (Asia/Dhaka), with a 0-5 intensity level per day.
- Turns rating history into chart-ready points (month label, rating, contest name).
- The **browser never talks to Codeforces**. The server fetches and caches everything, then passes the data to the page as JSON.

#### `groq_service`

- Asks a Groq-hosted model (`openai/gpt-oss-20b`) for a short three-line bio about helping the people around me with AI/ML.
- Anything over 35 words gets rejected, including old long bios still sitting in the cache.
- 8-second timeout, low reasoning effort, and a modest temperature so it stays consistent.
- No API key, AI is down, or it rambles? It falls back to the last good cached bio, then the hand-written one.

#### `live_data`

- The orchestrator: cache check, parallel fetch, then save and fall back.
- Guaranteed to never raise because of a network or cache problem.
- The view also wraps the call in a `try/except` as a second safety net.

### Frontend

- **Server-rendered Django templates** (`base.html` and `dashboard/index.html`). No React, no build step.
- **One stylesheet** with design tokens (colors, fonts, spacing) in a single block at the top, so re-theming is a few-line change.
- **`widgets.js`** (vanilla JS) draws the **Chart.js** rating chart and heatmap from JSON that Django embeds in the page, and runs the rotating card, vibe switcher and sticker.
- Font Awesome icons, Google Fonts (handwritten headings and Inter), and `prefers-reduced-motion` support: the ticker stops and the card stops auto-rotating.
- Fully responsive: the desktop layout collapses to a single column on phones.

## Project layout

```text
Portfolio/
├── manage.py
├── requirements.txt
├── portfolio_project/        # Django project config
│   ├── settings.py           # env helpers, DB, static files, cache TTLs
│   ├── urls.py               # /admin/ and the single page
│   └── wsgi.py
├── dashboard/                # the one app
│   ├── views.py              # profile config, lore, rotator items, index view
│   ├── models.py             # 3 cache tables
│   ├── admin.py              # cache rows visible in /admin/
│   ├── tests.py              # resilience and static-file tests
│   └── services/
│       ├── live_data.py      # parallel fetch, cache and fallback orchestrator
│       ├── github_service.py
│       ├── codeforces_service.py
│       └── groq_service.py
├── templates/
│   ├── base.html
│   └── dashboard/index.html
└── static/dashboard/
    ├── css/style.css
    ├── js/widgets.js
    └── img/                  # profile, artists, YouTubers, film posters, book covers
```

## Design choices (aka why I built it like this)

- **Cache everything, block on nothing.** A portfolio shouldn't be slow because Codeforces is having a moment.
- **Parallel over sequential.** All stale fetches run at once, so the wait is the *slowest* single call, not all of them added up.
- **Graceful degradation over perfection.** Every external dependency has a fallback, so the worst case is "a bit less fancy", never "broken".
- **No secrets in the browser.** API keys live in environment variables on the server. Visitors only ever see rendered HTML.
- **Tiny stack on purpose.** Django, Postgres and a sprinkle of vanilla JS. Fewer moving parts means fewer things to break at 2am.
- **Static files done right.** WhiteNoise handles compressed, fingerprinted assets, and on Vercel they're served from the CDN.

## Tests

A small test suite guards the stuff that matters:

- **"Everything's down" test:** Groq, GitHub and Codeforces all fail, and the page still returns 200, shows the fallback bio, hides unknown star counts, and shows "—" for unknown Codeforces numbers.
- **"No broken links" test:** every CSS, JS and image file the page points to actually exists.

## Tech stack

| Layer | What |
|---|---|
| Backend | Python, Django |
| Database | PostgreSQL |
| AI | Groq API |
| External data | GitHub REST API, Codeforces API |
| Frontend | Django templates, vanilla JS, Chart.js, Font Awesome |
| Static files | WhiteNoise |
| Hosting | Vercel |

Built with Django, caffeine, and a questionable amount of Adele and Joji on shuffle.