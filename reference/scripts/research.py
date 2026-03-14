"""All-in-one research script — scrapes Reddit, HN, ProductHunt in one run.

Usage:
    python research.py --topic "AI agent marketplace" --keywords "AI agent,hire AI,agent benchmark"
    python research.py --topic "vibe coding" --keywords "vibe code,AI coding,Lovable,Bolt" --output /tmp/research.json
    python research.py --topic "EU AI Act compliance" --sources reddit,hn --format text
"""

import argparse
import json
import sys
import time
from datetime import datetime

# Import individual scrapers
from reddit_scraper import get_top_posts, search_subreddit
from hn_scraper import scrape_front_page, scrape_show_hn, scrape_ask_hn

# ProductHunt import is optional (needs StealthyFetcher)
try:
    from producthunt_scraper import scrape_category as ph_scrape
    PH_AVAILABLE = True
except Exception:
    PH_AVAILABLE = False


DEFAULT_SUBREDDITS = ["SaaS", "startups", "Entrepreneur", "artificial"]


def research_reddit(keywords: list[str], subreddits: list[str], timeframe: str = "month", limit: int = 15) -> dict:
    """Run Reddit research across subreddits and keywords."""
    results = {"top_posts": [], "search_results": []}

    # Get top posts from each subreddit
    for sub in subreddits:
        posts = get_top_posts(sub, timeframe, limit)
        results["top_posts"].extend(posts)
        time.sleep(1)

    # Search each keyword across subreddits
    for keyword in keywords:
        for sub in subreddits:
            posts = search_subreddit(sub, keyword, "top", timeframe, limit)
            results["search_results"].extend(posts)
            time.sleep(1)

    # Deduplicate by title
    seen = set()
    for key in ["top_posts", "search_results"]:
        unique = []
        for post in results[key]:
            title = post.get("title", "")
            if title not in seen:
                seen.add(title)
                unique.append(post)
        results[key] = sorted(unique, key=lambda p: p.get("score", 0), reverse=True)

    return results


def research_hn(days: int = 3) -> dict:
    """Run HN research across front page, Show HN, and Ask HN."""
    results = {"front_page": [], "show_hn": [], "ask_hn": []}

    results["front_page"] = scrape_front_page()
    results["show_hn"] = scrape_show_hn()
    results["ask_hn"] = scrape_ask_hn()

    return results


def research_producthunt(category: str = "ai", limit: int = 20) -> dict:
    """Run ProductHunt research."""
    if not PH_AVAILABLE:
        return {"error": "ProductHunt scraper not available (StealthyFetcher missing)"}
    products = ph_scrape(category, limit)
    return {"products": products}


def format_text_report(topic: str, reddit: dict, hn: dict, ph: dict) -> str:
    """Format research results as readable text report."""
    lines = [
        f"# Research Report: {topic}",
        f"# Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "=" * 60,
        "REDDIT SIGNALS",
        "=" * 60,
        "",
        "## Top Posts (by upvotes):",
    ]

    for post in reddit.get("top_posts", [])[:20]:
        lines.append(f"  [{post.get('score', 0):>5}] r/{post.get('subreddit', '?')} | {post['title']}")
        if post.get("selftext"):
            lines.append(f"          {post['selftext'][:150]}")

    lines.extend(["", "## Search Results (by relevance):"])
    for post in reddit.get("search_results", [])[:20]:
        lines.append(f"  [{post.get('score', 0):>5}] r/{post.get('subreddit', '?')} | {post['title']}")

    lines.extend([
        "",
        "=" * 60,
        "HACKER NEWS SIGNALS",
        "=" * 60,
        "",
        "## Front Page:",
    ])
    for post in hn.get("front_page", [])[:15]:
        lines.append(f"  [{post.get('score', 0):>4}] {post['title']}")

    lines.extend(["", "## Show HN (What builders are making):"])
    for post in hn.get("show_hn", [])[:15]:
        lines.append(f"  {post['title']}")

    lines.extend(["", "## Ask HN (What people need):"])
    for post in hn.get("ask_hn", [])[:15]:
        lines.append(f"  {post['title']}")

    if ph.get("products"):
        lines.extend([
            "",
            "=" * 60,
            "PRODUCTHUNT SIGNALS",
            "=" * 60,
            "",
        ])
        for p in ph["products"][:15]:
            if "raw_text" in p:
                lines.append(p["raw_text"][:1000])
            else:
                lines.append(f"  {p.get('name', 'Unknown')} — {p.get('description', '')}")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="All-in-one web research")
    parser.add_argument("--topic", required=True, help="Research topic (e.g., 'AI agent marketplace')")
    parser.add_argument("--keywords", default="", help="Comma-separated search keywords")
    parser.add_argument("--subreddits", default="", help="Comma-separated subreddits (default: SaaS,startups,Entrepreneur,artificial)")
    parser.add_argument("--sources", default="reddit,hn", help="Comma-separated sources: reddit,hn,producthunt")
    parser.add_argument("--timeframe", default="month", help="Reddit time range: hour,day,week,month,year,all")
    parser.add_argument("--days", type=int, default=1, help="HN days to look back")
    parser.add_argument("--limit", type=int, default=15, help="Max results per source")
    parser.add_argument("--output", default="", help="Output file path (default: stdout)")
    parser.add_argument("--format", default="text", choices=["text", "json"], help="Output format")
    args = parser.parse_args()

    keywords = [k.strip() for k in args.keywords.split(",") if k.strip()] if args.keywords else [args.topic]
    subreddits = [s.strip() for s in args.subreddits.split(",") if s.strip()] if args.subreddits else DEFAULT_SUBREDDITS
    sources = [s.strip() for s in args.sources.split(",")]

    reddit_data, hn_data, ph_data = {}, {}, {}

    if "reddit" in sources:
        print("Scraping Reddit...", file=sys.stderr)
        reddit_data = research_reddit(keywords, subreddits, args.timeframe, args.limit)
        print(f"  Found {len(reddit_data.get('top_posts', []))} top posts, {len(reddit_data.get('search_results', []))} search results", file=sys.stderr)

    if "hn" in sources:
        print("Scraping Hacker News...", file=sys.stderr)
        hn_data = research_hn(args.days)
        print(f"  Found {len(hn_data.get('front_page', []))} front page, {len(hn_data.get('show_hn', []))} Show HN, {len(hn_data.get('ask_hn', []))} Ask HN", file=sys.stderr)

    if "producthunt" in sources:
        print("Scraping ProductHunt (may take 15-30s)...", file=sys.stderr)
        ph_data = research_producthunt(limit=args.limit)
        print(f"  Found {len(ph_data.get('products', []))} products", file=sys.stderr)

    if args.format == "json":
        output = json.dumps({
            "topic": args.topic,
            "keywords": keywords,
            "generated_at": datetime.now().isoformat(),
            "reddit": reddit_data,
            "hackernews": hn_data,
            "producthunt": ph_data,
        }, indent=2, ensure_ascii=False)
    else:
        output = format_text_report(args.topic, reddit_data, hn_data, ph_data)

    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        print(f"\nSaved to {args.output}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
