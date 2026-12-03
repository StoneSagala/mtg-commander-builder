#!/usr/bin/env python3
"""
fetch-edhtop16.py — Cache cEDH tournament data from EDHTop16 as a card-quality signal.

EDHTop16 (https://edhtop16.com) collects cEDH tournament results (TopDeck.gg) with full
decklists. The pages are server-rendered and embed their data, so this script reads the
public pages only (its GraphQL API accepts persisted queries only).

Cached in _shared/current/edhtop16.json:
  staples      {card: {type, rate}}       play rate of ~1300 staples over the last year
  commanders   [{name, meta_share, entries}]  most played commanders (6 months, 50+ players)
  commander_staples {commander: {stats, decks, cards: {card: share}}}  with --commander

Tournament data is four-player cEDH: use it as a quality hint, not a build list. Bracket 3
decks still respect the Game Changer cap, the no-stax rule and the player's avoid list, and
some four-player staples are weak in 1v1 (Gemstone Caverns, Training Center, tax effects).
See deckbuilding/docs/tournament-insights.md.

Usage:
    python deckbuilding/scripts/fetch-edhtop16.py                       # staples + commander meta
    python deckbuilding/scripts/fetch-edhtop16.py --print               # also print top cards per type
    python deckbuilding/scripts/fetch-edhtop16.py --check "Swan Song" "Beast Within"
    python deckbuilding/scripts/fetch-edhtop16.py --commander "Vivi Ornitier" --decks 10
    python deckbuilding/scripts/fetch-edhtop16.py --commander "Vivi Ornitier" --compare deckbuilding/brews/vivi-ornitier-review.md
"""
import argparse
from collections import Counter
import html
import json
from pathlib import Path
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '_shared'))
from freshness import atomic_json, utcnow
import card_quality

BASE = 'https://edhtop16.com'
CACHE = ROOT / '_shared/current/edhtop16.json'
PAUSE = 1.0  # seconds between page requests
SCRIPT = re.compile(r'<script[^>]*>(.*?)</script>', re.S)
META_ROW = re.compile(r'href="/commander/([^"]+)".*?Meta Share: ([\d.]+)%\s*/\s*Entries: (\d+)', re.S)
TYPE_ORDER = ('Land', 'Creature', 'Planeswalker', 'Instant', 'Sorcery', 'Artifact', 'Enchantment', 'Battle')

if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8')


def fetch_page(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (MTGCommanderBuilder edhtop16)'})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode('utf-8', errors='replace')


def router_data(page):
    """Return the embedded Relay payload (window.__router_ops) or ''."""
    return next((s for s in SCRIPT.findall(page) if '__router_ops' in s), '')


def iter_objects(blob):
    """Yield every JSON object in the payload that starts with an "id" field."""
    decoder = json.JSONDecoder()
    for match in re.finditer(r'\{"id":"', blob):
        try:
            obj, _ = decoder.raw_decode(blob, match.start())
        except ValueError:
            continue
        yield obj


def parse_staples(page):
    """{card name: {'type', 'rate'}} from the /staples page."""
    staples = {}
    for obj in iter_objects(router_data(page)):
        name = obj.get('name')
        if name and 'playRateLastYear' in obj and name not in staples:
            staples[name] = {'type': obj.get('type', ''), 'rate': round(float(obj['playRateLastYear']), 4)}
    return staples


def parse_meta(page):
    """[{name, meta_share, entries}] from the home page, in page order."""
    rows = []
    for href, share, entries in META_ROW.findall(page):
        name = html.unescape(urllib.parse.unquote(href))
        if name not in [r['name'] for r in rows]:
            rows.append({'name': name, 'meta_share': round(float(share) / 100, 4), 'entries': int(entries)})
    return rows


def parse_commander_page(page):
    """Stats and top entries (standing, record, decklist path) from a /commander/<name> page."""
    blob = router_data(page)
    stats = re.search(r'"conversionRate":([\d.]+),"metaShare":([\d.]+),"count":(\d+)', blob)
    decoder = json.JSONDecoder()
    entries, seen = [], set()
    for match in re.finditer(r'"standing":', blob):
        try:
            obj, _ = decoder.raw_decode(blob, blob.rfind('{', 0, match.start()))
        except ValueError:
            continue
        url = obj.get('decklistUrl') or ''
        if url.startswith('/tournament/') and url not in seen:
            seen.add(url)
            entries.append({'standing': obj.get('standing'), 'wins': obj.get('wins'), 'losses': obj.get('losses'),
                            'draws': obj.get('draws'), 'url': url})
    return {
        'stats': {'conversion_rate': float(stats.group(1)), 'meta_share': float(stats.group(2)),
                  'entries': int(stats.group(3))} if stats else {},
        'entries': entries,
    }


def parse_decklist(page):
    """Card names of one tournament decklist page."""
    names = []
    for obj in iter_objects(router_data(page)):
        if obj.get('name') and 'type' in obj and 'manaCost' in obj and obj['name'] not in names:
            names.append(obj['name'])
    return names


def card_type(type_line):
    head = re.split('—|�| - ', type_line)[0]
    return next((t for t in TYPE_ORDER if t in head), 'Other')


def load_cache(path=CACHE):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def commander_staples(name, decks, max_standing=16):
    """Fetch up to `decks` top-`max_standing` decklists of a commander and count card inclusion."""
    info = parse_commander_page(fetch_page(f'{BASE}/commander/' + urllib.parse.quote(name, safe='')))
    picks = [e for e in info['entries'] if (e['standing'] or 999) <= max_standing][:decks]
    counts = Counter()
    for entry in picks:
        time.sleep(PAUSE)
        counts.update(parse_decklist(fetch_page(BASE + entry['url'])))
    total = len(picks)
    return {
        'checked_at': utcnow().isoformat(),
        'stats': info['stats'],
        'decks': total,
        'max_standing': max_standing,
        'cards': {card: round(n / total, 3) for card, n in counts.most_common()} if total else {},
    }


def deck_names(path):
    text = Path(path).read_text(encoding='utf-8').split('\n## ')[0]
    return {m.group(2).strip() for m in re.finditer(r'^(\d+)\s+(.+?)\s*$', text, re.M)}


def compare(entry, deck_file, threshold=0.5):
    """Cards in at least `threshold` of the tournament lists that the deck does not play,
    marked GC / stax / avoid so bracket 3 picks stay legal for the player."""
    data = card_quality.load_data()
    rules = json.loads((ROOT / '_shared/current/commander.json').read_text(encoding='utf-8'))
    gcs = {n for names in rules['game_changers'].values() for n in names}
    have = deck_names(deck_file)
    have |= {n.split(' // ')[0] for n in have}
    rows = []
    for card, share in entry['cards'].items():
        if share < threshold or card in have or card.split(' // ')[0] in have:
            continue
        tag = 'stax' if card in data['stax'] else 'avoid' if card in data['avoid'] else 'GC' if card in gcs else ''
        rows.append((share, card, tag))
    return rows


def main():
    parser = argparse.ArgumentParser(description='Cache EDHTop16 cEDH tournament data as a quality signal.')
    parser.add_argument('--print', action='store_true', help='Print the top cards per type')
    parser.add_argument('--check', nargs='*', metavar='CARD', help='Show the tournament play rate of these cards (uses the cache)')
    parser.add_argument('--commander', metavar='NAME', help='Also fetch top-16 decklists of this commander')
    parser.add_argument('--decks', type=int, default=8, help='Decklists to fetch with --commander (default 8)')
    parser.add_argument('--compare', metavar='DECKFILE', help='With --commander: list tournament cards (50%%+) missing from this deck')
    args = parser.parse_args()

    cache = load_cache()
    if args.check:
        staples = cache.get('staples', {})
        if not staples:
            print('No cache yet. Run this script without --check first.')
            sys.exit(1)
        for name in args.check:
            info = staples.get(name)
            print(f'{name}: ' + (f"{info['rate']:.0%} of eligible tournament decks ({card_type(info['type'])})" if info else 'not in the EDHTop16 staples list'))
        return

    if not args.commander or 'staples' not in cache:
        staples = parse_staples(fetch_page(BASE + '/staples'))
        if len(staples) < 200:
            print(f'Only {len(staples)} staples parsed; page layout may have changed. Cache not updated.')
            sys.exit(1)
        time.sleep(PAUSE)
        cache.update({'source': BASE, 'checked_at': utcnow().isoformat(), 'staples': staples,
                      'commanders': parse_meta(fetch_page(BASE + '/'))})
        print(f"Cached {len(staples)} staples and {len(cache['commanders'])} commanders")

    if args.commander:
        entry = commander_staples(args.commander, args.decks)
        cache.setdefault('commander_staples', {})[args.commander] = entry
        stats = entry['stats']
        print(f"{args.commander}: {entry['decks']} top-16 decklists, conversion "
              f"{stats.get('conversion_rate', 0):.0%}, meta share {stats.get('meta_share', 0):.1%}")
        if args.compare:
            rows = compare(entry, args.compare)
            print(f'Played in 50%+ of these lists but not in {args.compare}:')
            for share, card, tag in rows:
                print(f'  {share:4.0%}  {card}' + (f'  [{tag}]' if tag else ''))
    atomic_json(CACHE, cache)
    print(f'Cache → {CACHE.relative_to(ROOT)}')

    if args.print:
        groups = {}
        for name, info in cache['staples'].items():
            groups.setdefault(card_type(info['type']), []).append((info['rate'], name))
        for kind in TYPE_ORDER:
            top = sorted(groups.get(kind, []), reverse=True)[:25]
            if top:
                print(f'\n{kind}: ' + '; '.join(f'{n} {r:.0%}' for r, n in top))


if __name__ == '__main__':
    main()
