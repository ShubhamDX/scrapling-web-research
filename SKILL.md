---
name: scrapling-web-research
description: Use when researching market trends, startup ideas, competitor analysis, or gathering opinions from Reddit, Hacker News, ProductHunt, Google Trends, and YC. Bypasses bot protection using Scrapling library.
---

# Web Research with Scrapling

Research market signals, startup trends, and user sentiment by scraping Reddit, Hacker News, ProductHunt, Google Trends, and YC RFS — with anti-bot bypass.

## Prerequisites

- Python 3.10+
- Scrapling library (auto-installed by setup script)

Run setup once:
```bash
bash SKILL_DIR/reference/scripts/setup.sh
```

## Workflow

```
Task Progress:
- [ ] Step 1: Define research objective and keywords
- [ ] Step 2: Run setup (if first time)
- [ ] Step 3: Select sources to scrape
- [ ] Step 4: Run scraping scripts
- [ ] Step 5: Synthesize findings into document
```

### Step 1: Define Research Objective

Before scraping, clarify:
- **Topic**: What are we researching? (e.g., "AI agent marketplace demand")
- **Keywords**: 3-5 search terms (e.g., "AI agent", "hire AI", "agent marketplace")
- **Sources**: Which platforms matter? (default: all)
- **Output**: Quick summary or full document?

### Step 2: Setup (First Time Only)

```bash
bash SKILL_DIR/reference/scripts/setup.sh
```

This creates a venv at `/tmp/scrapling-research-env` with all dependencies. Survives across sessions until system restart.

### Step 3: Select Sources

| Source | Best For | Method | Anti-Bot |
|--------|----------|--------|----------|
| **Reddit** | User opinions, pain points, product feedback | JSON API (`api.reddit.com`) | Built-in (API endpoint) |
| **Hacker News** | Developer trends, Show HN launches, Ask HN needs | Scrapling `Fetcher` | `stealthy_headers=True` |
| **ProductHunt** | Product launches, categories, reviews | Scrapling `StealthyFetcher` | Headless browser (Cloudflare bypass) |
| **Google Trends** | Search volume trends, rising topics | Scrapling `Fetcher` | `stealthy_headers=True` |
| **YC RFS** | What YC wants funded, macro trends | Simple `WebFetch` | Not needed |

### Step 4: Run Scraping Scripts

**All-in-one research** (recommended):
```bash
source /tmp/scrapling-research-env/bin/activate && python3 SKILL_DIR/reference/scripts/research.py \
  --topic "AI agent marketplace" \
  --keywords "AI agent,hire AI,agent benchmark,agent evaluation" \
  --output /tmp/research-output.json
```

**Individual source scripts:**

**Reddit** (fastest, highest signal):
```bash
source /tmp/scrapling-research-env/bin/activate && python3 SKILL_DIR/reference/scripts/reddit_scraper.py \
  --subreddits "SaaS,startups,Entrepreneur,artificial" \
  --query "AI agent marketplace" \
  --sort top \
  --timeframe month \
  --limit 20
```

**Hacker News**:
```bash
source /tmp/scrapling-research-env/bin/activate && python3 SKILL_DIR/reference/scripts/hn_scraper.py \
  --pages front,show,ask \
  --days 3
```

**ProductHunt** (slower — uses headless browser):
```bash
source /tmp/scrapling-research-env/bin/activate && python3 SKILL_DIR/reference/scripts/producthunt_scraper.py \
  --category "ai" \
  --limit 30
```

### Step 5: Synthesize Findings

After collecting data, create a research document:

1. **Signals**: Group findings by theme (pain points, trends, opportunities)
2. **Evidence**: Include upvote counts, post titles, direct quotes
3. **Gaps**: What's NOT being built that people want?
4. **Ranking**: Score ideas by signal strength, market size, competition

Save to: `docs/plans/YYYY-MM-DD-<topic>-research.md`

## Source-Specific Notes

### Reddit — JSON API Method

Reddit blocks most scrapers but their JSON API works reliably:

```python
# Append .json to any Reddit URL OR use api.reddit.com
# MUST include User-Agent header

# Top posts:
curl -s -H "User-Agent: ResearchBot/1.0" "https://api.reddit.com/r/SaaS/top?t=month&limit=20"

# Search:
curl -s -H "User-Agent: ResearchBot/1.0" "https://api.reddit.com/r/SaaS/search?q=AI+agent&sort=top&t=year&limit=20"

# Alternative: Scrapling on old.reddit.com
# CSS selectors: p.title a::text (post titles), a.search-title::text (search results)
```

Key subreddits for startup/AI research:
- `r/SaaS` — SaaS builders, revenue posts, pain points
- `r/startups` — founder stories, funding, validation
- `r/Entrepreneur` — business ideas, revenue reports
- `r/artificial` — AI news, product launches, industry trends
- `r/ChatGPT` — consumer AI sentiment, product feedback
- `r/MachineLearning` — technical AI trends, research papers

### Hacker News — Scrapling Fetcher

```python
from scrapling.fetchers import Fetcher

page = Fetcher.get("https://news.ycombinator.com/show", stealthy_headers=True)
titles = page.css("span.titleline a::text").getall()
```

Pages: `/front` (top), `/show` (launches), `/ask` (questions), `/front?day=YYYY-MM-DD` (specific date)

### ProductHunt — StealthyFetcher Required

ProductHunt uses Cloudflare. Must use headless browser:

```python
from scrapling.fetchers import StealthyFetcher

page = StealthyFetcher.fetch("https://www.producthunt.com/categories/ai", headless=True)
text = page.get_all_text()  # Full page text
```

**Note:** StealthyFetcher is slower (10-30s per page). Use sparingly. Requires `scrapling install` for browser deps.

### Google Trends — API Endpoint

```python
# Google Trends renders via JS. Use their internal API:
curl -s "https://trends.google.com/trends/api/dailytrends?hl=en-US&tz=-330&geo=US&ns=15"
# Strip first 6 chars of response before parsing JSON

# Or use Scrapling Fetcher on the HTML page:
page = Fetcher.get("https://trends.google.com/trending?geo=US", stealthy_headers=True)
```

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Using `www.reddit.com` directly | Use `api.reddit.com` or `old.reddit.com` |
| Missing User-Agent header on Reddit | Always include `User-Agent: ResearchBot/1.0` |
| Using Fetcher on ProductHunt | Use `StealthyFetcher` — Cloudflare blocks regular requests |
| Scraping too fast | Add 1-2s delay between requests to avoid rate limits |
| Not activating venv | Always `source /tmp/scrapling-research-env/bin/activate` first |
| Trying to scrape Twitter/X | Nitter instances are mostly dead. Skip Twitter or use API. |

## Error Handling

| Error | Cause | Fix |
|-------|-------|-----|
| `403 Forbidden` | Bot detection | Switch to `StealthyFetcher` with `headless=True` |
| `ModuleNotFoundError: curl_cffi` | Incomplete install | Run `pip install "scrapling[all]"` |
| `No module named 'scrapling'` | Venv not activated | `source /tmp/scrapling-research-env/bin/activate` |
| Empty response from Reddit | Rate limited | Wait 30s, reduce `limit` parameter |
| StealthyFetcher hangs | Browser timeout | Set `timeout=30` parameter |
| `scrapling install` fails | Missing browser deps | Run `playwright install chromium` manually |
