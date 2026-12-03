"""Card-quality review: player rules (no stax, avoid list), removal quality and 1v1 land checks.

Pure functions over Scryfall card dicts so they can be tested offline. Data lives in
card_quality.json next to this file; the optional cEDH staple cache comes from
deckbuilding/scripts/fetch-cedh-staples.py.
"""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(__file__).with_name('card_quality.json')
CEDH_CACHE = ROOT / '_shared/current/cedh-staples.json'
TIER_ORDER = {'S': 0, 'A': 1, 'B': 2}

# Lands that only enter untapped with two or more opponents (Battlebond, Training Center style).
MULTI_OPPONENT_LAND = re.compile(r'enters? (?:the battlefield )?tapped unless you have two or more opponents', re.I)
ENTERS_TAPPED = re.compile(r'enters (?:the battlefield )?tapped', re.I)
TAPPED_ESCAPE = re.compile(r"unless|you may pay|if you don.t|if you control|otherwise", re.I)
# Fastlands, checklands, slowlands, reveal lands: fine in 3+ colors, worse than a basic in a 2-color deck.
CONDITIONAL_TAPPED = re.compile(r'enters (?:the battlefield )?tapped unless', re.I)
TWO_COLOR_LAND_HINT = 'conditional tapped land in a 1-2 color deck; play a basic (fetchable, never tapped), a fetch, a pathway or an untapped utility land instead'
REMOVAL_TEXT = re.compile(r'\b(destroy|exile|deals? \d+ damage to (?:any|target)|return target (?:creature|nonland permanent)|gets? -\d+/-\d+)', re.I)


def load_data(path=DATA):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def load_cedh_staples(path=CEDH_CACHE):
    """Return {card name: best rank} from the cEDH cache (overall list and the lands/artifacts/creatures
    lists), or {} if it was never fetched."""
    try:
        cache = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    ranks = {}
    for key in ('cards', 'lands', 'artifacts', 'creatures'):
        for rank, name in enumerate(cache.get(key, []), 1):
            ranks[name] = min(rank, ranks.get(name, rank))
    return ranks


REMINDER = re.compile(r'\([^)]*\)')


def _text(card):
    faces = card.get('card_faces') or []
    text = ' '.join([card.get('oracle_text', '')] + [face.get('oracle_text', '') for face in faces])
    return REMINDER.sub('', text)  # reminder text (e.g. delve's "exile") is not an effect


def _front(name):
    return name.split(' // ')[0]


def _within(colors, identity):
    return set(colors) <= set(identity)


def review(cards, identity, data=None, cedh=None):
    """Review resolved Scryfall cards. Returns a dict of findings.

    stax / avoid are player-rule violations (fail); weak_removal and tapped_lands are warnings.
    """
    data = data or load_data()
    cedh = load_cedh_staples() if cedh is None else cedh
    tiers = data['removal']
    def known(name, table):
        return name if name in table else _front(name) if _front(name) in table else None

    names = [card.get('name', '') for card in cards if not card.get('_not_found')]
    in_deck = set(names) | {_front(n) for n in names}
    stax_set = set(data['stax'])
    stax = [n for n in names if known(n, stax_set)]
    avoid = [{'name': n, 'reason': data['avoid'][known(n, data['avoid'])]} for n in names if known(n, data['avoid'])]
    weak = [{'name': n, 'tier': 'B', 'note': tiers[known(n, tiers)]['note']} for n in names
            if known(n, tiers) and tiers[known(n, tiers)]['tier'] == 'B']
    unknown_removal = []
    tapped = []
    for card in cards:
        if card.get('_not_found'):
            continue
        name, text, types = card['name'], _text(card), card.get('type_line', '')
        if 'Land' in types and 'Basic' not in types:
            if MULTI_OPPONENT_LAND.search(text):
                tapped.append({'name': name, 'reason': 'enters tapped in 1v1 (needs two or more opponents)'})
            elif ENTERS_TAPPED.search(text) and not TAPPED_ESCAPE.search(text):
                tapped.append({'name': name, 'reason': 'always enters tapped'})
            elif len(set(identity)) <= 2 and CONDITIONAL_TAPPED.search(text):
                tapped.append({'name': name, 'reason': TWO_COLOR_LAND_HINT})
        elif (not known(name, tiers) and not known(name, data['avoid']) and REMOVAL_TEXT.search(text)
              and ('Instant' in types or 'Sorcery' in types) and card.get('cmc', 0) >= 4):
            unknown_removal.append({'name': name, 'cmc': card.get('cmc')})
    upgrades = sorted(
        (n for n, info in tiers.items() if info['tier'] in ('S', 'A') and n not in in_deck and _within(info['colors'], identity)),
        key=lambda n: (TIER_ORDER[tiers[n]['tier']], cedh.get(n, 999), n))
    staples = sorted((n for n in names if known(n, cedh)), key=lambda n: cedh[known(n, cedh)])
    missing_auto = [n for n in data.get('always_include', []) if n not in in_deck]
    ramp = data.get('ramp', {})
    weak_ramp = [{'name': n, 'note': ramp[known(n, ramp)]['note']} for n in names
                 if known(n, ramp) and ramp[known(n, ramp)]['tier'] == 'B']
    ramp_upgrades = sorted(
        (n for n, info in ramp.items() if info['tier'] in ('S', 'A') and info['kind'] not in ('land', 'ritual')
         and not info.get('game_changer') and not info.get('conditional') and n not in in_deck
         and _within(info['colors'], identity)),
        key=lambda n: (TIER_ORDER[ramp[n]['tier']], cedh.get(n, 999), n))
    return {
        'stax': stax,
        'avoid': avoid,
        'weak_removal': weak,
        'expensive_removal': unknown_removal,
        'tapped_lands': tapped,
        'removal_upgrades': upgrades[:8],
        'cedh_staples': staples,
        'missing_auto_includes': missing_auto,
        'weak_ramp': weak_ramp,
        'ramp_upgrades': ramp_upgrades[:8],
        'pass': not stax and not avoid,
    }


# ── Deck structure (lands, ramp, interaction, curve) ─────────────────────────
# Calibrated on 100 EDHTop16 top-16 lists, see deckbuilding/docs/tournament-insights.md.
MANA_TEXT = re.compile(r'add \{|add (?:one|two|three|x) mana|adds? (?:one|two|three) mana|(?<!it were )mana of any (?:one )?(?:color|type)', re.I)
LAND_RAMP = re.compile(r'search your library for [^.]*lands?\b[^.]*onto the battlefield|play an additional land|'
                       r'put (?:a|up to \w+) land cards? from your hand onto the battlefield', re.I)
COST_REDUCER = re.compile(r'spells you cast cost \{\d\} less', re.I)
TREASURE = re.compile(r'create (?:a|an|one|two|three|x|that many) (?:tapped )?treasure', re.I)
COUNTER = re.compile(r'counter target|change the target|choose new targets for target', re.I)
REMOVAL_AURA = re.compile(r"enchanted (?:creature|permanent) (?:is an? |loses all|can't attack)", re.I)
REMOVAL = re.compile(r'(?:destroy|exile) (?:another )?(?:target|each|all|up to)|return (?:target|up to \w+ target)[^.]*to (?:its|their) owner|'
                     r'deals? (?:\d+|x|that much) damage to (?:any target|target creature|each creature)|'
                     r'target (?:creature|permanent) gets -|-\d+/-\d+ until end of turn|sacrifices? (?:a|an) (?:creature|artifact|enchantment|permanent|nonland)', re.I)
FREE_SPELL = re.compile(r"rather than pay (?:this spell's|its) mana cost|if you control a commander, you may cast", re.I)


def _front_type(card):
    faces = card.get('card_faces') or []
    return faces[0].get('type_line', '') if faces and faces[0].get('type_line') else card.get('type_line', '').split(' // ')[0]


def classify(card):
    """Set of structural roles: land, mdfc_land, ramp, ritual, interaction, cheap_interaction, free."""
    front, full, text = _front_type(card), card.get('type_line', ''), _text(card)
    faces = card.get('card_faces') or []
    if faces and 'Land' in full and 'Land' not in front:  # MDFC: the land back is not ramp
        text = REMINDER.sub('', faces[0].get('oracle_text', ''))
    roles = set()
    if 'Land' in front:
        return {'land'}
    if 'Land' in full:
        roles.add('mdfc_land')
    spell = 'Instant' in front or 'Sorcery' in front
    if MANA_TEXT.search(text) and spell:
        roles.add('ritual')
    elif MANA_TEXT.search(text) or LAND_RAMP.search(text) or COST_REDUCER.search(text) or TREASURE.search(text):
        roles.add('ramp')
    if COUNTER.search(text) or REMOVAL.search(text) or REMOVAL_AURA.search(text):
        roles.add('interaction')
        fast = 'Instant' in front or re.search(r'\bflash\b', text, re.I)
        if FREE_SPELL.search(text):
            roles.add('free')
        if fast and (card.get('cmc', 0) <= 2 or 'free' in roles):
            roles.add('cheap_interaction')
    return roles


def structure(cards, names, targets):
    """Count structural roles over the decklist (`names` keeps duplicates, e.g. 9 Island) and compare them
    with `targets` (lands/ramp/interaction ranges, cheap_interaction_min, avg_mv_max, cheap_min,
    expensive_mv, expensive_max_without_ramp). Returns counts plus warning lines."""
    lookup = {}
    for card in cards:
        if not card.get('_not_found'):
            lookup[card['name'].lower()] = card
            lookup[_front(card['name']).lower()] = card
    counts = {k: 0 for k in ('land', 'mdfc_land', 'ramp', 'ritual', 'interaction', 'cheap_interaction', 'free', 'cheap')}
    mvs, expensive = [], []
    for name in names:
        card = lookup.get(name.lower()) or lookup.get(_front(name).lower())
        if not card:
            continue
        roles = classify(card)
        for role in roles:
            counts[role] += 1
        if 'land' not in roles:
            mv = card.get('cmc', 0) or 0
            mvs.append(mv)
            counts['cheap'] += mv <= 2
            if mv >= targets.get('expensive_mv', 6):
                expensive.append(card['name'])
    counts['avg_mv'] = round(sum(mvs) / len(mvs), 2) if mvs else 0
    counts['expensive'] = expensive
    ramp_total = counts['ramp']  # player rule 2026-12-02: rituals are no lasting ramp
    warn = []
    lo, hi = targets['lands']
    land_eff = counts['land'] + min(counts['mdfc_land'], 2)  # up to 2 MDFCs count as lands
    if not lo <= land_eff <= hi:
        hint = 'cut lands for cheap ramp or MDFCs' if land_eff > hi else 'add lands (too many mulligans otherwise)'
        warn.append(f"Lands {counts['land']} + {counts['mdfc_land']} MDFC (target {lo}-{hi}, max 2 MDFC count): {hint}")
    if ramp_total < targets['ramp'][0]:
        warn.append(f"Ramp {ramp_total} (target {targets['ramp'][0]}-{targets['ramp'][1]}): add tier S/A ramp from ramp-tiers.md")
    if counts['interaction'] < targets['interaction'][0]:
        warn.append(f"Interaction {counts['interaction']} (target {targets['interaction'][0]}-{targets['interaction'][1]}): add cheap removal/counters from removal-tiers.md")
    if counts['cheap_interaction'] < targets.get('cheap_interaction_min', 0):
        warn.append(f"Cheap instant-speed interaction {counts['cheap_interaction']} (target {targets['cheap_interaction_min']}+ at <=2 MV or free)")
    if counts['avg_mv'] > targets.get('avg_mv_max', 99):
        warn.append(f"Average nonland mana value {counts['avg_mv']} (target <= {targets['avg_mv_max']}): lower the curve")
    if counts['cheap'] < targets.get('cheap_min', 0):
        warn.append(f"Cards at 0-2 mana value {counts['cheap']} (target {targets['cheap_min']}+)")
    if ramp_total < targets.get('heavy_ramp', 16) and len(expensive) > targets.get('expensive_max_without_ramp', 99):
        warn.append(f"{len(expensive)} cards at {targets.get('expensive_mv', 6)}+ mana with only {ramp_total} ramp: each must win "
                    f"or swing the game at once ({', '.join(expensive)})")
    counts['warnings'] = warn
    return counts


def summary(result):
    """One-line-per-finding text for reports."""
    lines = []
    if result['stax']:
        lines.append('Stax (player rule: no stax): ' + ', '.join(result['stax']))
    for item in result['avoid']:
        lines.append(f"Avoid {item['name']}: {item['reason']}")
    for item in result['weak_removal']:
        lines.append(f"Weak removal {item['name']} (tier {item['tier']}): {item['note']}")
    for item in result['expensive_removal']:
        lines.append(f"Check removal {item['name']}: mana value {item['cmc']:g}, not in the tier list")
    for item in result['tapped_lands']:
        lines.append(f"Land {item['name']}: {item['reason']}")
    for item in result.get('weak_ramp', []):
        lines.append(f"Weak ramp {item['name']} (tier B): {item['note']}")
    if result.get('weak_ramp'):
        lines.append('Better ramp in these colors: ' + ', '.join(result['ramp_upgrades']))
    if result.get('missing_auto_includes'):
        lines.append('Missing auto-includes (every deck): ' + ', '.join(result['missing_auto_includes']))
    if result['weak_removal'] or result['avoid'] or result['expensive_removal']:
        lines.append('Better removal in these colors: ' + ', '.join(result['removal_upgrades']))
    return lines
