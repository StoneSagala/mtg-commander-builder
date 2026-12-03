# Tournament Insights (EDHTop16)

What strong decks really look like, measured on cEDH tournament results, and what that means for the
player's default: **strong, optimized bracket 3, played 1v1**.

Source: [EDHTop16](https://edhtop16.com) (TopDeck.gg tournament results with full decklists), read on 2026-11-18.
Sample: 100 decklists that finished top 16, five each from the 20 most played commanders (6 months, events with 50+ players),
plus the staples page (play rate of 1,341 cards over the last year).
Refresh: `python deckbuilding/scripts/fetch-edhtop16.py` → `_shared/current/edhtop16.json`.

## Deck structure: tournament lists vs. our decks

| | Top-16 lists (median, p25–p75) | Our 7 decks (2026-11-18) |
|---|---|---|
| Lands | 25 (24–27) | 33–38 |
| Ramp (rocks, dorks, cost reducers) | 15 (13–17) + 3 rituals | 6–12 |
| Avg nonland mana value | 2.04 (1.9–2.2) | 2.3–2.7 |
| Cards at 0–2 mana value | 49 (44–53) | 26–41 |
| Cards at 5+ mana value | 4 (2–5) | 3–6 |
| Interaction (counters + removal) | 16 (8 + 8) | 9–22 |
| Free spells (pitch / commander-free) | 6 | 0–4 |
| Instant-speed cards | 30 | 8–31 |
| Tutors | 7 | 0–5 |

Lessons:
- **Cheap beats big.** Half of a tournament deck costs 0–2 mana. Expensive cards are rare and win the game
  on the spot. Player rule (2026-11-18): a 6+ mana card in a deck without heavy ramp must win or swing the
  game at once (e.g. not Contagion Engine).
- **Mana comes from cheap ramp, not lands.** Fewer lands, more 0–2 mana rocks and dorks. Bracket 3 keeps more
  lands than cEDH because fast-mana Game Changers (Mana Vault, Chrome Mox, Ancient Tomb) are capped.
- **Interaction is cheap and instant.** Counters and removal at 1–2 mana or free, held up while developing.
- **Blue dominates.** Most top commanders are blue: counters, cantrips and card flow are the backbone.

## Targets for strong bracket 3 (1v1)

Checked by `validate-deck.py` (section "Deck structure", warnings only); ranges live in `_shared/ratios.py`,
curve targets in `_shared/card_quality.json` → `structure`.

| | Target |
|---|---|
| Lands | 32–35 (MDFCs with a land back count as half a land: 2–4 good ones fit most decks) |
| Ramp | 12–14 |
| Interaction | 12–16, of them 6+ instant speed at ≤2 mana or free |
| Avg nonland mana value | ≤ 2.5 |
| Cards at 0–2 mana value | 35+ |
| Cards at 6+ mana value | at most 2 without heavy ramp (16+), each must win or swing the game |

## Strong cards that fit bracket 3 (no Game Changers, no stax)

From the top-16 lists, by function (share of the 100 lists):
- **Counters:** Swan Song 58, Flusterstorm 69, Mental Misstep 69, Pact of Negation 69, An Offer You Can't Refuse 49,
  Force of Negation 49, Pyroblast 47, Red Elemental Blast 43, Deflecting Swat 73 (redirect), Mindbreak Trap 63.
- **Removal / tempo:** Chain of Vapor 44, Snapback 30, Into the Flood Maw 28, Swords to Plowshares 15, Lightning Bolt 15.
- **Ramp:** Sol Ring 100, Lotus Petal 95, Mox Amber 74 (legends), Mox Opal 70 (artifacts), Arcane Signet 59,
  Springleaf Drum 42, Birds of Paradise 42, Fellwar Stone 30; rituals in storm decks (Rite of Flame 57, Dark Ritual 40).
- **Card flow:** Mystic Remora 69, Borne Upon a Wind 49, Faerie Mastermind 38, Vexing Bauble 36, Gitaxian Probe 23.
- **MDFCs (spell + land):** Sink into Stupor // Soporific Springs (29% play rate), Sea Gate Restoration, Shatterskull Smashing,
  Sundering Eruption, Pinnacle Monk // Mystic Peak, Hydroelectric Specimen. Also playable: Agadeem's Awakening,
  Turntimber Symbiosis, Emeria's Call style cards when the front side fits the plan.

These tiers are in `removal-tiers.md` and `ramp-tiers.md`.

## Four-player bias: do not copy blindly

Tournament cEDH is four-player. In 1v1:
- **Gemstone Caverns** is in all 100 lists because in a four-player game you usually do not start. In 1v1 that is only half the games.
- **Training Center, Sea of Clouds, Rejuvenating Springs** enter tapped with one opponent (avoid list).
- **Tax and stax pieces** (Esper Sentinel 53, Grand Abolisher, Drannith Magistrate, Opposition Agent) are common; Esper Sentinel is a soft tax and not on the stax list, the others are
  but against the player's no-stax rule.
- Tutors and two-card combos are the cEDH win plan; bracket 3 allows neither combos nor more than 3 Game Changers.

## Commander meta (6 months, 50+ players)

Top meta share: Kraum/Tymna 7.5%, Kinnan 6.6%, Rograkh/Thrasios 5.0%, Rograkh/Silas Renn 4.3%, Sisay 3.9%,
Thrasios/Tymna 3.0%, Dargo/Tymna 2.0%, Ral 2.0%, Ishai/Rograkh 1.9%, **Vivi Ornitier 1.8% (conversion 17%)**.
Conversion rates (share of entries that reach the top cut) of the top 20 range from 12% to 26%.

Compare one of our decks with its commander's tournament lists:
`python deckbuilding/scripts/fetch-edhtop16.py --commander "Vivi Ornitier" --compare deckbuilding/brews/vivi-ornitier-review.md`
(cards in 50%+ of the lists that the deck lacks, tagged [GC], [stax], [avoid]).
