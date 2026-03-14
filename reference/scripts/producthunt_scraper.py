"""ProductHunt scraper using Scrapling StealthyFetcher (headless browser).

Requires: scrapling install (for browser dependencies)

Usage:
    python producthunt_scraper.py --category "ai"
    python producthunt_scraper.py --category "developer-tools" --limit 20
    python producthunt_scraper.py --url "https://www.producthunt.com/categories/ai" --format json
"""

import argparse
import json
import sys

try:
    from scrapling.fetchers import StealthyFetcher, Fetcher
except ImportError:
    print("Error: scrapling not installed. Run: bash setup.sh", file=sys.stderr)
    sys.exit(1)


PH_BASE = "https://www.producthunt.com"

# Known category URL mappings (ProductHunt redirects some)
CATEGORY_MAP = {
    "ai": "ai-software",
    "artificial-intelligence": "ai-software",
    "developer-tools": "developer-tools",
    "saas": "saas",
    "productivity": "productivity",
    "marketing": "marketing",
    "design": "design-tools",
    "fintech": "fintech",
    "health": "health-fitness",
    "education": "education",
    "e-commerce": "e-commerce",
    "no-code": "no-code",
}


def scrape_category(category: str, limit: int = 30) -> list[dict]:
    """Scrape a ProductHunt category page using StealthyFetcher."""
    # Resolve category slug
    slug = CATEGORY_MAP.get(category.lower(), category.lower())
    url = f"{PH_BASE}/categories/{slug}"

    try:
        page = StealthyFetcher.fetch(url, headless=True)
    except Exception as e:
        print(f"StealthyFetcher failed: {e}. Trying regular Fetcher...", file=sys.stderr)
        page = Fetcher.get(url, stealthy_headers=True, follow_redirects=True)

    if page.status != 200:
        print(f"Failed to fetch {url}: HTTP {page.status}", file=sys.stderr)
        return []

    text = page.get_all_text()
    if not text or len(text) < 100:
        print(f"Page returned empty content for {url}", file=sys.stderr)
        return []

    # Parse the full page text into structured data
    # ProductHunt's rendered page has product names, descriptions, ratings
    products = []
    lines = text.split("\n")

    i = 0
    while i < len(lines) and len(products) < limit:
        line = lines[i].strip()

        # Look for product rating patterns (e.g., "4.8 ( 654 reviews )")
        if "reviews" in line.lower() and "(" in line:
            # The product name is typically a few lines before the rating
            product = {"source": "producthunt", "category": slug}

            # Look back for name and description
            for j in range(max(0, i - 5), i):
                prev = lines[j].strip()
                if prev and len(prev) > 3 and not prev.startswith("•") and "reviews" not in prev.lower():
                    if "name" not in product:
                        product["name"] = prev
                    elif "description" not in product:
                        product["description"] = prev

            product["rating_line"] = line
            if product.get("name"):
                products.append(product)

        i += 1

    # Fallback: extract any useful text if structured parsing fails
    if not products:
        return [{"raw_text": text[:5000], "source": "producthunt", "category": slug, "note": "Structured parsing failed, raw text provided"}]

    return products


def scrape_url(url: str, limit: int = 30) -> list[dict]:
    """Scrape a specific ProductHunt URL."""
    try:
        page = StealthyFetcher.fetch(url, headless=True)
    except Exception:
        page = Fetcher.get(url, stealthy_headers=True, follow_redirects=True)

    text = page.get_all_text()
    return [{"raw_text": text[:5000] if text else "", "source": "producthunt", "url": url}]


def main():
    parser = argparse.ArgumentParser(description="Scrape ProductHunt")
    parser.add_argument("--category", default="ai", help="Category to scrape (e.g., ai, developer-tools, saas)")
    parser.add_argument("--url", default="", help="Direct URL to scrape (overrides category)")
    parser.add_argument("--limit", type=int, default=30, help="Max products to extract")
    parser.add_argument("--output", default="", help="Output file path (default: stdout)")
    parser.add_argument("--format", default="text", choices=["text", "json"], help="Output format")
    args = parser.parse_args()

    if args.url:
        products = scrape_url(args.url, args.limit)
    else:
        products = scrape_category(args.category, args.limit)

    if args.format == "json":
        output = json.dumps(products, indent=2, ensure_ascii=False)
    else:
        lines = [f"ProductHunt: {args.category or args.url} ({len(products)} results)\n"]
        for p in products:
            if "raw_text" in p:
                lines.append(p["raw_text"][:2000])
            else:
                name = p.get("name", "Unknown")
                desc = p.get("description", "")
                rating = p.get("rating_line", "")
                lines.append(f"  {name}")
                if desc:
                    lines.append(f"    {desc}")
                if rating:
                    lines.append(f"    {rating}")
                lines.append("")
        output = "\n".join(lines)

    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        print(f"Saved {len(products)} products to {args.output}", file=sys.stderr)
    else:
        print(output)


if __name__ == "__main__":
    main()
