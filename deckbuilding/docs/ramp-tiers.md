# Ramp Tiers (artifacts, mana dorks, lands)

Built from the EDHREC cEDH top lists for artifacts, creatures and lands
(`python deckbuilding/scripts/fetch-cedh-staples.py`, cache `_shared/current/cedh-staples.json`) and adjusted for
**strong bracket 3, played 1v1**. Machine-readable data: `_shared/card_quality.json` → `ramp`.
`validate-deck.py` warns about tier-B ramp and suggests better non-Game-Changer ramp in the deck's colors.

## Auto-includes in every deck
Sol Ring, Arcane Signet, Lotus Petal, Fellwar Stone (`always_include`).

## Artifacts
| Tier | Cards | Note |
|---|---|---|
| S | Sol Ring, Lotus Petal, Arcane Signet, Fellwar Stone, Talismans in the deck's colors | cEDH staples, 0–2 mana |
| A | Signets in the deck's colors, Mox Amber (many legends), Relic of Legends (legend decks), Mox Opal (artifact decks), Springleaf Drum | good, but a Talisman of the same pair is better than the Signet |
| B | Mind Stone, Thought Vessel, Everflowing Chalice, Commander's Sphere, Coalition Relic, Astral Cornucopia, Gilded Lotus, Worn Powerstone, Hedron Archive | colorless or 3+ mana; replace when possible |
| GC | Mana Vault, Chrome Mox, Mox Diamond, Grim Monolith, Lion's Eye Diamond | top cEDH ramp, but each uses one of the 3 Game Changer slots |
| Avoid | Chromatic Lantern | rejected by the player |

## Mana dorks
| Tier | Cards |
|---|---|
| S | Birds of Paradise, Noble Hierarch, Ignoble Hierarch, Delighted Halfling, Deathrite Shaman, Llanowar Elves, Elvish Mystic, Fyndhorn Elves, Avacyn's Pilgrim, Elves of Deep Shadow, Bloom Tender, Faeburrow Elder, Enduring Vitality, Tinder Wall |
| A | Biophagus (counter decks), Incubation Druid, Kami of Whispered Hopes (counter decks) |
| Avoid | Paradise Druid, Lotus Cobra (outside landfall decks), Dryad of the Ilysian Grove — rejected by the player |

## Rituals and spirit guides
Dark Ritual, Rite of Flame, Simian Spirit Guide, Elvish Spirit Guide: tier A, but only in storm / spellslinger / combo decks
(EDHTop16 lists run a median of 3 rituals). Never suggested as generic upgrades (`conditional`).

## Lands
| Tier | Cards | Note |
|---|---|---|
| S | Command Tower (2+ colors), true duals, fetches, shocks, City of Brass and Mana Confluence (3+ colors), channel lands (Boseiju, Otawara, Takenuma, Eiganjo, Sokenzan), Urza's Saga, Cavern of Souls (creature decks) | untapped |
| GC | Gaea's Cradle, Ancient Tomb, Serra's Sanctum | only with a free Game Changer slot |
| B | Exotic Orchard, Gemstone Caverns (in all 100 EDHTop16 top-16 lists, but four-player: you rarely start there) | depend on the single opponent or the opening hand in 1v1 |
| Avoid in 1v1 | Training Center, Sea of Clouds, Rejuvenating Springs and every "tapped unless you have two or more opponents" land | high on cEDH lists only because cEDH is played four-player |

1–2 color decks: no fastlands, checklands, slowlands, reveal lands or triomes — basics are fetchable and never tapped
(see `removal-tiers.md` → land base by color count).
