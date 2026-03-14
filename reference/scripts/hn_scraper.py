"""Hacker News scraper using Scrapling.

Usage:
    python hn_scraper.py --pages front,show,ask --days 3
    python hn_scraper.py --pages show --days 1
    python hn_scraper.py --pages front --days 7 --format json --output /tmp/hn.json
"""

import argparse
import json
import sys
from datetime import datetime, timedelta

try:
    from scrapling.fetchers import Fetcher
except ImportError:
    print("Error: scrapling not installed. Run: bash setup.sh", file=sys.stderr)
    sys.exit(1)


HN_BASE = "https://news.ycombinator.com"


def scrape_page(url: str) -> list[dict]:
    """Scrape a single HN page and extract post titles + metadata."""
    page = Fetcher.get(url, stealthy_headers=True, timeout=15)
    if page.status != 200:
        return []

    posts = []
    title_links = page.css("span.titleline > a")
    score_elements = page.css("span.score::text").getall()

    for i, link in enumerate(title_links):
        title = link.css("::text").get("")
        href = link.attrib.get("href", "")

        if not title or len(title.strip()) < 5:
            continue

        # Make relative URLs absolute
        if href and not href.startswith("http"):
            href = f"{HN_BASE}/{href}"

        score = 0
        if i < len(score_elements):
            try:
                score = int(score_elements[i].replace(" points", "").replace(" point", ""))
            except (ValueError, IndexError):
                pass

        posts.append({
            "title": title.strip(),
            "url": href,
            "score": score,
            "source": "hackernews",
        })

    return posts


def scrape_front_page(day: str = "") -> list[dict]:
    """Scrape HN front page, optionally for a specific date."""
    if day:
        url = f"{HN_BASE}/front?day={day}"
    else:
        url = HN_BASE
    return scrape_page(url)


def scrape_show_hn() -> list[dict]:
    """Scrape Show HN page."""
    posts = scrape_page(f"{HN_BASE}/show")
    return [p for p in posts if p["title"].lower().startswith("show hn")]


def scrape_ask_hn() -> list[dict]:
    """Scrape Ask HN page."""
    posts = scrape_page(f"{HN_BASE}/ask")
    return [p for p in posts if "ask hn" in p["title"].lower() or "tell hn" in p["title"].lower()]


def main():
    parser = argparse.ArgumentParser(description="Scrape Hacker News")
    parser.add_argument("--pages", default="front,show,ask", help="Comma-separated pages: front,show,ask")
    parser.add_argument("--days", type=int, default=1, help="Number of past days for front page (default: 1)")
    parser.add_argument("--output", default="", help="Output file path (default: stdout)")
    parser.add_argument("--format", default="text", choices=["text", "json"], help="Output format")
    args = parser.parse_args()

    pages = [p.strip() for p in args.pages.split(",")]
    all_posts = []

    for page_type in pages:
        if page_type == "front":
            if args.days <= 1:
                posts = scrape_front_page()
                for p in posts:
                    p["page"] = "front"
                all_posts.extend(posts)
            else:
                for i in range(args.days):
                    day = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
                    posts = scrape_front_page(day)
                    for p in posts:
                        p["page"] = f"front:{day}"
                    all_posts.extend(posts)

        elif page_type == "show":
            posts = scrape_show_hn()
            for p in posts:
                p["page"] = "show"
            all_posts.extend(posts)

        elif page_type == "ask":
            posts = scrape_ask_hn()
            for p in posts:
                p["page"] = "ask"
            all_posts.extend(posts)

    if args.format == "json":
        output = json.dumps(all_posts, indent=2, ensure_ascii=False)
    else:
        lines = []
        current_page = ""
        for post in all_posts:
            page_label = post.get("page", "")
            if page_label != current_page:
                current_page = page_label
                lines.append(f"\n=== {page_label.upper()} ===")
            score_str = f"[{post.get('score', 0):>4}]" if post.get("score") else "[   -]"
            lines.append(f"  {score_str} {post['title']}")
        output = "\n".join(lines)

    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        print(f"Saved {len(all_posts)} posts to {args.output}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
