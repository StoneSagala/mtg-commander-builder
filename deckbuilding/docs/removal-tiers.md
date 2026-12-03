# Removal Tiers and Player Rules

Read this before choosing interaction for any build or upgrade. The machine-readable list is
`_shared/card_quality.json`; `validate-deck.py` checks every deck against it.

## Player defaults (unless the player says otherwise)
- Strong, optimized bracket 3: max 3 Game Changers, no two-card combos, high card quality.
- No stax (list in `card_quality.json` → `stax`).
- Best possible land base: true duals, shocks, fetches, untapped lands. No lands that enter tapped
  in 1v1 (Battlebond lands, "tapped unless you have two or more opponents").
- Land base by color count:
  - 1-2 colors: true dual, shock, fetches (all that find the dual/shock), pathway, painland, horizon
    land, untapped utility lands (channel lands, Command Tower) and **basics**. No fastlands (Spirebluff
    Canal), checklands (Sulfur Falls), slowlands, reveal lands or triomes: a basic is fetchable and
    never enters tapped.
  - 3+ colors: add triomes (fetchable), checklands/fastlands only where they fix a real gap; still no
    lands that are always tapped in 1v1.
- Never Sylvan Library.
- Auto-includes in every deck: Sol Ring, Arcane Signet, Lotus Petal, Fellwar Stone (`card_quality.json` → `always_include`).
- Games are 1v1: anything that gives "each opponent" or "its controller" something is a real gift.

## How to pick removal
1. Start from tier S, then A, in the deck's colors. Cheap (0–2 mana), instant speed and exile beat
   everything else. Free spells (Deadly Rollick, Snuff Out, Solitude, Fury, Force of Vigor) are best.
2. Use cEDH play rate as a quality signal: `python deckbuilding/scripts/fetch-cedh-staples.py`
   caches the EDHREC cEDH top cards; cards that top tables play are almost always the right answer.
3. Only fall back to tier B when the deck needs a specific effect the better cards cannot do.
4. Never play the `avoid` cards. In 1v1, Beast Within and Generous Gift hand the only opponent a 3/3
   for 3 mana. Pongify and Rapid Hybridization also give a 3/3, but cost 1 and answer real threats,
   which is why cEDH plays them.

## Tier overview
| Color | S | A | B (replace when possible) |
|---|---|---|---|
| W | Swords to Plowshares, Path to Exile, Solitude | March of Otherworldly Light, Prismatic Ending, Fateful Absence | Portable Hole |
| U | Pongify, Rapid Hybridization, Cyclonic Rift (GC) | Snap, Into the Flood Maw, Chain of Vapor, Snapback | — |
| U counters | Swan Song, An Offer You Can't Refuse, Force of Negation, Mana Drain | Flusterstorm, Mental Misstep, Mindbreak Trap, Pact of Negation, Dispel, Flare of Denial | — |
| B | Fatal Push, Snuff Out, Deadly Rollick, Dismember, Toxic Deluge | Infernal Grasp, Feed the Swarm, Cut Down, Bloodchief's Thirst | Murder, Hero's Downfall |
| R | Lightning Bolt, Fury, Pyroblast, Red Elemental Blast, Deflecting Swat | Chain Lightning, Abrade, Pyrokinesis | Chaos Warp |
| G | Nature's Claim, Force of Vigor | Tear Asunder | — |
| Multi | Assassin's Trophy, Abrupt Decay, Fire Covenant | Anguished Unmaking, Vindicate, Despark, Kolaghan's Command, Fire // Ice | Utter End, Prismari Command |
| Avoid | Beast Within, Generous Gift, Counterspell, Heroic Intervention (player: weak) | | |

Tournament play rates for these cards: `python deckbuilding/scripts/fetch-edhtop16.py --check "Card"` (see `tournament-insights.md`).
