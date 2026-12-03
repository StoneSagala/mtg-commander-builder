#!/usr/bin/env python3
"""
fetch-cedh-staples.py — Cache the most-played cEDH cards as a card-quality signal.

Sources: EDHREC "Top Cards" for cEDH (https://edhrec.com/top/cedh) plus the cEDH top lands,
artifacts and creatures pages, each in rank order. Used for the removal and ramp rankings.
The list is a quality hint, not a build list: bracket 3 decks still respect the Game Changer
cap, the no-stax rule and the player's avoid list (see deckbuilding/docs/removal-tiers.md).

Usage:
    python deckbuilding/scripts/fetch-cedh-staples.py            # fetch and cache
    python deckbuilding/scripts/fetch-cedh-staples.py --print    # also print the ranked list
    python deckbuilding/scripts/fetch-cedh-staples.py --check "Swords to Plowshares" "Beast Within"
"""
import argparse
import html
import json
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '_shared'))
from freshness import atomic_json, utcnow
import card_quality

SOURCE = 'https://edhrec.com/top/cedh'
CATEGORY_SOURCES = {
    'lands': 'https://edhrec.com/top/lands/cedh',
    'artifacts': 'https://edhrec.com/top/artifacts/cedh',
    'creatures': 'https://edhrec.com/top/creatures/cedh',
}
NAME_SPAN = re.compile(r'class="[^"]*_name">([^<]+)</span>')

if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')


def parse_staples(page):
    """Return card names in page order, without duplicates."""
    names = []
    for raw in NAME_SPAN.findall(page):
        name = html.unescape(raw).strip()
        if name and name not in names:
            names.append(name)
    return names


def fetch_page(url=SOURCE):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (MTGCommanderBuilder cEDH staples)'})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode('utf-8', errors='replace')


def main():
    parser = argparse.ArgumentParser(description='Cache EDHREC cEDH top cards as a quality signal.')
    parser.add_argument('--print', action='store_true', help='Print the ranked list')
    parser.add_argument('--check', nargs='*', metavar='CARD', help='Show the cEDH rank of these cards (uses the cache)')
    args = parser.parse_args()

    if args.check:
        ranks = card_quality.load_cedh_staples()
        if not ranks:
            print('No cache yet. Run this script without --check first.')
            sys.exit(1)
        for name in args.check:
            rank = ranks.get(name)
            print(f'{name}: ' + (f'cEDH top {rank}' if rank else 'not in the cEDH top list'))
        return

    names = parse_staples(fetch_page())
    if len(names) < 50:
        print(f'Only {len(names)} cards parsed from {SOURCE}; page layout may have changed. Cache not updated.')
        sys.exit(1)
    cache = {'source': SOURCE, 'checked_at': utcnow().isoformat(), 'cards': names, 'category_sources': CATEGORY_SOURCES}
    for key, url in CATEGORY_SOURCES.items():
        try:
            cache[key] = parse_staples(fetch_page(url))
        except OSError as error:
            print(f'Could not fetch {key} ({error}); keeping the overall list only.')
    atomic_json(card_quality.CEDH_CACHE, cache)
    extra = ', '.join(f'{len(cache[k])} {k}' for k in CATEGORY_SOURCES if k in cache)
    print(f'Cached {len(names)} cEDH staples ({extra}) → {card_quality.CEDH_CACHE.relative_to(ROOT)}')
    if args.print:
        for rank, name in enumerate(names, 1):
            print(f'{rank:3}. {name}')


if __name__ == '__main__':
    main()
