"""Heuristic build ratios, not official format rules. Shared by both tools."""
BRACKET_BASELINES = {
    1: {
        "lands":        (37, 38),
        "ramp":         (10, 12),
        "card_draw":    (8, 10),
        "interaction":  (10, 12),
        "board_wipes":  (2, 3),
        "win_cons":     (5, 7),
        "tutors":       (0, 2),
        "note": "Slower games — prioritize resilience and redundancy over efficiency.",
    },
    2: {
        "lands":        (37, 38),
        "ramp":         (10, 12),
        "card_draw":    (8, 10),
        "interaction":  (10, 12),
        "board_wipes":  (2, 3),
        "win_cons":     (5, 7),
        "tutors":       (0, 2),
        "note": "Precon-level power. More redundancy, fewer tutors.",
    },
    3: {
        "lands":        (35, 38),
        "ramp":         (12, 14),
        "card_draw":    (8, 10),
        "interaction":  (12, 16),
        "board_wipes":  (1, 2),
        "win_cons":     (4, 6),
        "tutors":       (0, 4),
        "note": "Strong, optimized bracket 3 for 1v1 (player default). Low curve (avg MV <= 2.5, 35+ cards at "
                "0-2 MV), cheap instant-speed interaction. Tournament lists run 25 lands + 15 ramp at avg MV 2.0 "
                "(deckbuilding/docs/tournament-insights.md); bracket 3 keeps more lands because it has fewer fast-mana "
                "Game Changers. Player rule 2026-12-02: 36 lands default (up to 2 MDFC count), too many mulligans "
                "with 30-33 lands.",
    },
    4: {
        "lands":        (33, 36),
        "ramp":         (12, 16),
        "card_draw":    (8, 10),
        "interaction":  (12, 16),
        "board_wipes":  (1, 2),
        "win_cons":     (2, 4),
        "tutors":       (4, 8),
        "note": "High power. Tutors replace redundancy. Fast mana prioritized.",
    },
    5: {
        "lands":        (24, 28),
        "ramp":         (14, 20),
        "card_draw":    (6, 10),
        "interaction":  (14, 20),
        "board_wipes":  (0, 1),
        "win_cons":     (1, 2),
        "tutors":       (6, 10),
        "note": "cEDH. Measured on 100 EDHTop16 top-16 lists (2026-11): median 25 lands, 15 ramp + 3 rituals, "
                "16 interaction (8 counters), 7 tutors, avg MV 2.0. Speed > resilience.",
    },
}


# ---------------------------------------------------------------------------
# Strategy overrides — keyed to brief slugs
# ---------------------------------------------------------------------------

STRATEGY_OVERRIDES = {
    # Engine overrides
    "graveyard": {
        "note": "Graveyard decks can run slightly fewer lands (lands in yard = resources). "
                "Shuffle effects are anti-synergy.",
        "lands_adj": -1,
    },
    "lands": {
        "note": "Lands decks want more lands than baseline — lands ARE the engine.",
        "lands_adj": +4,
        "ramp_adj": -2,
    },
    "artifacts": {
        "note": "Prioritize mana rocks over land ramp. Artifact hate is a real threat.",
    },
    "enchantress": {
        "note": "Draw engine is built into the strategy. May reduce dedicated draw slots.",
        "card_draw_adj": -2,
    },
    "spellslinger": {
        "note": "Instants and sorceries generate value. Cantrips count toward draw.",
        "card_draw_adj": -1,
    },

    # Game plan overrides
    "combo": {
        "note": "Deterministic win lines. Fewer win cons, more tutors and protection.",
        "win_cons_adj": -2,
        "tutors_adj": +3,
    },
    "stax": {
        "note": "Taxing opponents replaces some interaction slots. Your board survives; "
                "theirs doesn't. Board wipes become less necessary.",
        "interaction_adj": +2,
        "board_wipes_adj": -1,
    },
    "control": {
        "note": "Win from inevitability. More interaction, fewer win cons needed.",
        "interaction_adj": +2,
        "win_cons_adj": -1,
    },
    "go-wide": {
        "note": "Board wipes are dangerous to your own board. Prefer asymmetrical sweepers.",
        "board_wipes_flag": "Prefer asymmetrical sweepers only — mass wipes hurt your board.",
    },
    "politics": {
        "note": "Political decks win through table dynamics. Interaction slots can be "
                "redirected to pillowfort and deal-making pieces.",
    },

    # Win condition overrides
    "commander-damage": {
        "note": "Commander IS the primary win con. Equipment and auras count as win con support. "
                "Protection becomes critical — commander dying = losing the win con.",
        "win_cons_adj": -2,
        "note_extra": "Count commander as 1 win con. Add equipment/auras/buffs to win con package.",
    },
    "alternate-win-cons": {
        "note": "Alternate win con card is the primary target. Tutors to find it are critical.",
        "win_cons_adj": -2,
        "tutors_adj": +2,
    },
    "poison": {
        "note": "10 poison is the threshold. Proliferate effects and infect creatures are "
                "the win con package. Less overlap with regular damage.",
    },
    "mill": {
        "note": "Mill requires enough density to actually empty libraries. 7+ mill effects minimum.",
    },
}


