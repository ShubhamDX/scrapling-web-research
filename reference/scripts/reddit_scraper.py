"""Reddit scraper using JSON API (no auth needed) + Scrapling fallback.

Usage:
    python reddit_scraper.py --subreddits "SaaS,startups" --query "AI agent" --sort top --timeframe month --limit 20
    python reddit_scraper.py --subreddits "Entrepreneur" --mode top --timeframe month --limit 25
    python reddit_scraper.py --subreddits "SaaS" --query "what tool wish existed" --sort top --timeframe year
"""

import argparse
import json
import sys
import time

try:
    from scrapling.fetchers import Fetcher
except ImportError:
    print("Error: scrapling not installed. Run: bash setup.sh", file=sys.stderr)
    sys.exit(1)


USER_AGENT = "ResearchBot/1.0"


def fetch_reddit_json(url: str) -> dict:
    """Fetch Reddit JSON API endpoint with proper headers."""
    try:
        page = Fetcher.get(
            url,
            stealthy_headers=True,
            follow_redirects=True,
            timeout=15,
        )
        if page.status == 200 and page.text:
            return json.loads(page.text)
    except Exception:
        pass
    return {}


def get_top_posts(subreddit: str, timeframe: str = "month", limit: int = 20) -> list[dict]:
    """Get top posts from a subreddit."""
    url = f"https://api.reddit.com/r/{subreddit}/top?t={timeframe}&limit={limit}"
    data = fetch_reddit_json(url)
    posts = []
    for child in data.get("data", {}).get("children", []):
        d = child.get("data", {})
        posts.append({
            "title": d.get("title", ""),
            "score": d.get("score", 0),
            "selftext": (d.get("selftext", "") or "")[:500],
            "num_comments": d.get("num_comments", 0),
            "url": d.get("url", ""),
            "subreddit": subreddit,
            "permalink": f"https://reddit.com{d.get('permalink', '')}",
        })
    return posts


def search_subreddit(subreddit: str, query: str, sort: str = "top", timeframe: str = "year", limit: int = 20) -> list[dict]:
    """Search within a subreddit."""
    encoded_query = query.replace(" ", "+")
    url = f"https://api.reddit.com/r/{subreddit}/search?q={encoded_query}&sort={sort}&t={timeframe}&restrict_sr=on&limit={limit}"
    data = fetch_reddit_json(url)
    posts = []
    for child in data.get("data", {}).get("children", []):
        d = child.get("data", {})
        posts.append({
            "title": d.get("title", ""),
            "score": d.get("score", 0),
            "selftext": (d.get("selftext", "") or "")[:500],
            "num_comments": d.get("num_comments", 0),
            "url": d.get("url", ""),
            "subreddit": d.get("subreddit", subreddit),
            "permalink": f"https://reddit.com{d.get('permalink', '')}",
        })
    return posts


def scrape_old_reddit(subreddit: str, query: str = "", timeframe: str = "month", limit: int = 20) -> list[dict]:
    """Fallback: scrape old.reddit.com HTML if JSON API fails."""
    if query:
        encoded = query.replace(" ", "+")
        url = f"https://old.reddit.com/r/{subreddit}/search?q={encoded}&sort=top&t={timeframe}&restrict_sr=on"
    else:
        url = f"https://old.reddit.com/r/{subreddit}/top/?t={timeframe}"

    page = Fetcher.get(url, stealthy_headers=True, follow_redirects=True, timeout=15)
    titles = page.css("p.title a::text").getall()
    if not titles:
        titles = page.css("a.search-title::text").getall()

    return [
        {"title": t.strip(), "score": 0, "subreddit": subreddit, "source": "old.reddit.com"}
        for t in titles[:limit]
        if t.strip() and len(t.strip()) > 5
    ]


def main():
    parser = argparse.ArgumentParser(description="Scrape Reddit for research")
    parser.add_argument("--subreddits", required=True, help="Comma-separated subreddit names (e.g., SaaS,startups)")
    parser.add_argument("--query", default="", help="Search query (empty = top posts)")
    parser.add_argument("--sort", default="top", choices=["top", "hot", "new", "relevance"], help="Sort order")
    parser.add_argument("--timeframe", default="month", choices=["hour", "day", "week", "month", "year", "all"], help="Time range")
    parser.add_argument("--limit", type=int, default=20, help="Max posts per subreddit")
    parser.add_argument("--output", default="", help="Output JSON file path (default: stdout)")
    parser.add_argument("--format", default="text", choices=["text", "json"], help="Output format")
    args = parser.parse_args()

    subreddits = [s.strip() for s in args.subreddits.split(",")]
    all_posts = []

    for sub in subreddits:
        if args.query:
            posts = search_subreddit(sub, args.query, args.sort, args.timeframe, args.limit)
        else:
            posts = get_top_posts(sub, args.timeframe, args.limit)

        # Fallback to old.reddit.com HTML scraping if JSON API returns nothing
        if not posts:
            posts = scrape_old_reddit(sub, args.query, args.timeframe, args.limit)

        all_posts.extend(posts)
        time.sleep(1)  # Rate limit between subreddits

    # Sort by score descending
    all_posts.sort(key=lambda p: p.get("score", 0), reverse=True)

    if args.format == "json":
        output = json.dumps(all_posts, indent=2, ensure_ascii=False)
    else:
        lines = []
        for post in all_posts:
            lines.append(f"[{post.get('score', 0):>5}] r/{post.get('subreddit', '?')} | {post['title']}")
            if post.get("selftext"):
                lines.append(f"        {post['selftext'][:200]}")
            lines.append("")
        output = "\n".join(lines)

    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        print(f"Saved {len(all_posts)} posts to {args.output}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
