import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '_shared'))
import card_quality


def load(relative):
    spec = importlib.util.spec_from_file_location(Path(relative).stem, ROOT / relative)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def card(name, types='Instant', text='', cmc=1, faces=None):
    result = {'name': name, 'type_line': types, 'oracle_text': text, 'cmc': cmc}
    if faces:
        result['card_faces'] = faces
    return result


class CardQualityTests(unittest.TestCase):
    def review(self, cards, identity='WUBRG', cedh=None):
        return card_quality.review(cards, list(identity), cedh=cedh or {})

    def test_data_file_is_consistent(self):
        data = card_quality.load_data()
        for name, info in data['removal'].items():
            self.assertIn(info['tier'], card_quality.TIER_ORDER, name)
            self.assertTrue(set(info['colors']) <= set('WUBRG'), name)
        self.assertFalse(set(data['avoid']) & set(data['removal']))
        self.assertIn('Sylvan Library', data['avoid'])

    def test_stax_and_avoid_fail(self):
        result = self.review([card('Opposition Agent', 'Creature — Human Rogue'), card('Sylvan Library', 'Enchantment')])
        self.assertFalse(result['pass'])
        self.assertEqual(result['stax'], ['Opposition Agent'])
        self.assertEqual(result['avoid'][0]['name'], 'Sylvan Library')

    def test_beast_within_is_flagged_with_upgrades_in_colors(self):
        result = self.review([card('Beast Within', text='Destroy target permanent.', cmc=3)], identity='BG')
        self.assertFalse(result['pass'])
        self.assertIn('Assassin\'s Trophy', result['removal_upgrades'])
        self.assertNotIn('Swords to Plowshares', result['removal_upgrades'])

    def test_upgrades_skip_cards_already_in_deck(self):
        result = self.review([card('Chaos Warp', cmc=3), card('Fire // Ice', text='Fire deals 2 damage divided as you choose.')], identity='UR')
        self.assertEqual([w['name'] for w in result['weak_removal']], ['Chaos Warp'])
        self.assertNotIn('Fire // Ice', result['removal_upgrades'])

    def test_upgrades_prefer_cedh_staples_within_a_tier(self):
        result = self.review([card('Chaos Warp', cmc=3)], identity='R', cedh={'Pyroblast': 5, 'Lightning Bolt': 90})
        self.assertLess(result['removal_upgrades'].index('Pyroblast'), result['removal_upgrades'].index('Lightning Bolt'))

    def test_battlebond_land_is_tapped_in_1v1(self):
        text = 'Bountiful Promenade enters tapped unless you have two or more opponents.\n{T}: Add {G} or {W}.'
        result = self.review([card('Bountiful Promenade', 'Land', text, 0)])
        self.assertEqual(result['tapped_lands'][0]['reason'], 'enters tapped in 1v1 (needs two or more opponents)')

    def test_shock_and_check_lands_are_not_flagged(self):
        shock = 'As this land enters, you may pay 2 life. If you don\'t, it enters tapped.'
        check = 'This land enters tapped unless you control a Plains or an Island.'
        triome = 'This land enters tapped.\nCycling {3}'
        result = self.review([card('Hallowed Fountain', 'Land — Plains Island', shock, 0),
                              card('Glacial Fortress', 'Land', check, 0),
                              card('Raffine\'s Tower', 'Land — Plains Island Swamp', triome, 0)])
        self.assertEqual([land['name'] for land in result['tapped_lands']], ['Raffine\'s Tower'])

    def test_two_color_deck_flags_conditional_lands(self):
        fast = 'Spirebluff Canal enters the battlefield tapped unless you control two or fewer other lands.'
        shock = "As this land enters, you may pay 2 life. If you don't, it enters tapped."
        lands = [card('Spirebluff Canal', 'Land', fast, 0), card('Steam Vents', 'Land — Island Mountain', shock, 0)]
        two = self.review(lands, identity='UR')
        self.assertEqual([land['name'] for land in two['tapped_lands']], ['Spirebluff Canal'])
        self.assertIn('basic', two['tapped_lands'][0]['reason'])
        self.assertEqual(self.review(lands, identity='WUB')['tapped_lands'], [])

    def test_reminder_text_is_not_removal(self):
        cruise = card('Treasure Cruise', 'Sorcery', 'Delve (Each card you exile from your graveyard while casting this spell pays for {1}.)\nDraw three cards.', 8)
        self.assertEqual(self.review([cruise])['expensive_removal'], [])

    def test_unknown_expensive_removal_is_reported(self):
        result = self.review([card('Big Doom', 'Sorcery', 'Destroy target creature.', 5)])
        self.assertEqual(result['expensive_removal'], [{'name': 'Big Doom', 'cmc': 5}])
        self.assertTrue(result['pass'])

    def test_weak_ramp_gets_upgrades_without_game_changers(self):
        result = self.review([card('Mind Stone', 'Artifact', '{T}: Add {C}.', 2)], identity='UR')
        self.assertEqual([r['name'] for r in result['weak_ramp']], ['Mind Stone'])
        self.assertIn('Talisman of Creativity', result['ramp_upgrades'])
        self.assertNotIn('Mana Vault', result['ramp_upgrades'])
        self.assertNotIn('Talisman of Dominance', result['ramp_upgrades'])

    def test_player_rejected_ramp_and_multiplayer_lands_are_avoided(self):
        result = self.review([card('Paradise Druid', 'Creature — Elf Druid'), card('Training Center', 'Land')])
        self.assertEqual(sorted(a['name'] for a in result['avoid']), ['Paradise Druid', 'Training Center'])
        self.assertFalse(result['pass'])

    def test_missing_auto_includes_are_reported(self):
        result = self.review([card('Sol Ring', 'Artifact', '{T}: Add {C}{C}.', 1)])
        self.assertEqual(result['missing_auto_includes'], ['Arcane Signet', 'Lotus Petal', 'Fellwar Stone'])
        self.assertTrue(result['pass'])
        self.assertIn('Missing auto-includes (every deck): Arcane Signet, Lotus Petal, Fellwar Stone', card_quality.summary(result))

    def test_clean_deck_has_no_findings(self):
        autos = [card(n, 'Artifact', '', 0) for n in ('Sol Ring', 'Arcane Signet', 'Lotus Petal', 'Fellwar Stone')]
        result = self.review(autos + [card('Swords to Plowshares', text='Exile target creature.')], identity='W')
        self.assertTrue(result['pass'])
        self.assertEqual(card_quality.summary(result), [])


class CedhStapleTests(unittest.TestCase):
    def test_parse_keeps_order_and_dedupes(self):
        module = load('deckbuilding/scripts/fetch-cedh-staples.py')
        page = ('<span class="piGH7G_name">Sol Ring</span><span class="x_name">Demonic Tutor</span>'
                '<span class="piGH7G_name">Sol Ring</span><span class="piGH7G_name">Thassa&#x27;s Oracle</span>')
        self.assertEqual(module.parse_staples(page), ['Sol Ring', 'Demonic Tutor', "Thassa's Oracle"])

    def test_cache_round_trip_and_missing_cache(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'cedh.json'
            self.assertEqual(card_quality.load_cedh_staples(path), {})
            path.write_text(json.dumps({'cards': ['Sol Ring', 'Swords to Plowshares'], 'artifacts': ['Lotus Petal', 'Sol Ring']}), encoding='utf-8')
            self.assertEqual(card_quality.load_cedh_staples(path), {'Sol Ring': 1, 'Swords to Plowshares': 2, 'Lotus Petal': 1})


TARGETS = {'lands': (32, 35), 'ramp': (12, 14), 'interaction': (12, 16), 'cheap_interaction_min': 6,
           'avg_mv_max': 2.5, 'cheap_min': 35, 'expensive_mv': 6, 'expensive_max_without_ramp': 2, 'heavy_ramp': 16}


class StructureTests(unittest.TestCase):
    def test_classify_roles(self):
        roles = card_quality.classify
        self.assertEqual(roles(card('Island', 'Basic Land — Island', '({T}: Add {U}.)', 0)), {'land'})
        self.assertIn('ramp', roles(card('Arcane Signet', 'Artifact', '{T}: Add one mana of any color in your commander\'s color identity.', 2)))
        self.assertIn('ramp', roles(card('Farseek', 'Sorcery', 'Search your library for a Plains, Island, Swamp, or Mountain card, put it onto the battlefield tapped, then shuffle.', 2)))
        self.assertIn('ritual', roles(card('Dark Ritual', 'Instant', 'Add {B}{B}{B}.', 1)))
        swan = roles(card('Swan Song', 'Instant', 'Counter target enchantment, instant, or sorcery spell.', 1))
        self.assertTrue({'interaction', 'cheap_interaction'} <= swan)
        fon = roles(card('Force of Negation', 'Instant', "If it's not your turn, you may exile a blue card from your hand rather than pay this spell's mana cost. Counter target noncreature spell.", 3))
        self.assertTrue({'free', 'cheap_interaction'} <= fon)
        self.assertNotIn('cheap_interaction', roles(card('Vindicate', 'Sorcery', 'Destroy target permanent.', 3)))
        mdfc = card('Sink into Stupor // Soporific Springs', 'Instant // Land', 'Return target spell or nonland permanent an opponent controls to its owner\'s hand.', 3,
                    faces=[{'type_line': 'Instant', 'oracle_text': 'Return target spell or nonland permanent an opponent controls to its owner\'s hand.'},
                           {'type_line': 'Land', 'oracle_text': '{T}: Add {U}.'}])
        self.assertIn('mdfc_land', roles(mdfc))
        self.assertNotIn('ritual', roles(mdfc))
        narfi = card("King Narfi's Betrayal", 'Enchantment — Saga', 'You may spend mana as though it were mana of any type to cast those spells.', 3)
        self.assertNotIn('ramp', roles(narfi))
        self.assertIn('interaction', roles(card('Oblivion Ring', 'Enchantment', 'When this enchantment enters, exile another target nonland permanent.', 3)))
        swat = roles(card('Deflecting Swat', 'Instant', 'If you control a commander, you may cast this spell without paying its mana cost. You may choose new targets for target spell or ability.', 3))
        self.assertTrue({'interaction', 'free', 'cheap_interaction'} <= swat)
        self.assertIn('interaction', roles(card('Song of the Dryads', 'Enchantment — Aura', 'Enchant permanent\nEnchanted permanent is a colorless Forest land.', 3)))
        self.assertNotIn('interaction', roles(card('Rancor', 'Enchantment — Aura', 'Enchanted creature gets +2/+0 and has trample.', 1)))
        self.assertNotIn('land', roles(mdfc))

    def test_structure_counts_quantities_and_warns(self):
        cards = [card('Island', 'Basic Land — Island', '', 0), card('Sol Ring', 'Artifact', '{T}: Add {C}{C}.', 1),
                 card('Contagion Engine', 'Artifact', 'When this enters, put a -1/-1 counter on each creature target player controls.', 6),
                 card('Avenger of Zendikar', 'Creature — Elemental', 'When this enters, create a 0/1 Plant token for each land you control.', 7),
                 card('Craterhoof Behemoth', 'Creature — Beast', 'Haste', 8)]
        names = ['Island'] * 38 + ['Sol Ring', 'Contagion Engine', 'Avenger of Zendikar', 'Craterhoof Behemoth']
        s = card_quality.structure(cards, names, TARGETS)
        self.assertEqual((s['land'], s['ramp'], s['cheap']), (38, 1, 1))
        self.assertEqual(s['avg_mv'], 5.5)
        text = ' '.join(s['warnings'])
        for part in ('Lands 38', 'Ramp 1', 'Interaction 0', 'Average nonland mana value', '3 cards at 6+ mana'):
            self.assertIn(part, text)

    def test_structure_passes_lean_deck(self):
        cards = [card('Island', 'Basic Land — Island', '', 0), card('Sol Ring', 'Artifact', '{T}: Add {C}{C}.', 1),
                 card('Swan Song', 'Instant', 'Counter target enchantment, instant, or sorcery spell.', 1),
                 card('Brainstorm', 'Instant', 'Draw three cards, then put two cards from your hand on top of your library.', 1)]
        names = ['Island'] * 33 + ['Sol Ring'] * 12 + ['Swan Song'] * 12 + ['Brainstorm'] * 42
        self.assertEqual(card_quality.structure(cards, names, TARGETS)['warnings'], [])

    def test_structure_targets_exist_for_strong_brackets(self):
        data = card_quality.load_data()
        for bracket in ('3', '4', '5'):
            self.assertLessEqual(data['structure'][bracket]['avg_mv_max'], 2.5)


class Edhtop16Tests(unittest.TestCase):
    PAGE = ('<script>window.__router_ops = [{"x":[{"id":"Q2Fy","name":"Swan Song","type":"Instant","playRateLastYear":0.7412,'
            '"manaCost":"{U}"},{"id":"Q2Fz","name":"Island","type":"Basic Land — Island","playRateLastYear":0.39,"manaCost":""}],'
            '"e":[{"standing":1,"wins":6,"losses":0,"draws":1,"decklistUrl":"/tournament/t1/decklist/abc"},'
            '{"standing":40,"wins":2,"losses":4,"draws":0,"decklistUrl":"/tournament/t2/decklist/def"}],'
            '"s":{"conversionRate":0.17,"metaShare":0.018,"count":582}}]</script>')

    def setUp(self):
        self.module = load('deckbuilding/scripts/fetch-edhtop16.py')

    def test_parse_staples_and_decklist(self):
        staples = self.module.parse_staples(self.PAGE)
        self.assertEqual(staples['Swan Song'], {'type': 'Instant', 'rate': 0.7412})
        self.assertEqual(self.module.parse_decklist(self.PAGE), ['Swan Song', 'Island'])
        self.assertEqual(self.module.card_type('Basic Land — Island'), 'Land')

    def test_parse_commander_page(self):
        info = self.module.parse_commander_page(self.PAGE)
        self.assertEqual(info['stats'], {'conversion_rate': 0.17, 'meta_share': 0.018, 'entries': 582})
        self.assertEqual([e['standing'] for e in info['entries']], [1, 40])

    def test_parse_meta(self):
        page = ('<a href="/commander/Kraum%2C%20Ludevic&#x27;s%20Opus%20%2F%20Tymna%20the%20Weaver">x</a>'
                '<div>Meta Share: 7.50% / Entries: 1329</div><a href="/commander/Vivi%20Ornitier">y</a><div>Meta Share: 1.79% / Entries: 317</div>')
        rows = self.module.parse_meta(page)
        self.assertEqual(rows[0], {'name': "Kraum, Ludevic's Opus / Tymna the Weaver", 'meta_share': 0.075, 'entries': 1329})
        self.assertEqual(rows[1]['name'], 'Vivi Ornitier')

    def test_compare_tags_rule_breakers(self):
        with tempfile.TemporaryDirectory() as folder:
            deck = Path(folder) / 'deck.md'
            deck.write_text('Lands:\n10 Island\n1 Swan Song\n\n## Notes\n1 Mana Vault\n', encoding='utf-8')
            entry = {'cards': {'Swan Song': 1.0, 'Mana Vault': 1.0, 'Drannith Magistrate': 0.6, 'Flusterstorm': 0.5, 'Daze': 0.2}}
            rows = self.module.compare(entry, deck)
        self.assertEqual([(c, t) for _, c, t in rows], [('Mana Vault', 'GC'), ('Drannith Magistrate', 'stax'), ('Flusterstorm', '')])


class ValidatorQualityTests(unittest.TestCase):
    def test_structure_check_reports_counts(self):
        validator = load('deckbuilding/scripts/validate-deck.py')
        result = validator.check_structure([card('Island', 'Basic Land — Island', '', 0)], ['Island'] * 40, 3)
        self.assertTrue(result['pass'])
        self.assertIn('Lands 40', result['detail'])
        self.assertTrue(any('Lands 40' in w for w in result['warnings']))
        self.assertIn('Skipped', validator.check_structure([], [], 3, enabled=False)['detail'])

    def test_check_can_be_skipped(self):
        validator = load('deckbuilding/scripts/validate-deck.py')
        self.assertTrue(validator.check_card_quality([{'name': 'Sylvan Library', 'type_line': 'Enchantment'}], ['G'], enabled=False)['pass'])
        self.assertFalse(validator.check_card_quality([{'name': 'Sylvan Library', 'type_line': 'Enchantment'}], ['G'])['pass'])


if __name__ == '__main__':
    unittest.main()
