"""The rules; after that, that the records of games and deeds give the same as playing them did."""
import random
import unittest
from collections import defaultdict
from copy import deepcopy
from types import SimpleNamespace
from unittest import mock

import gibo

import naegong
from naegong import Book, match, ranks
from naegong.goods import CUBE, EMBLEM, PRODUCTS, TITLE
from naegong.match import Figures, Match, Mode
from naegong.missions import MISSIONS
from naegong.profile import FOR_EVER, Item, Profile, Record, Refused
from naegong.rating import GRADES, change, grade
from naegong.settings import DAILY_POINTS, GRADE_REWARD, LEAVE_LOSS, PLAY_TP_FROM, START_POINTS

NOW = 1798776635


class Lobby:
    """As much of one as a Match needs."""
    def __init__(self):
        self.now, self.players = NOW, {}

    def bring(self, game, name, bring):
        profile = self.players[name].profile
        profile.update(self.now)
        return bring(profile)


def Player(account, name="", gender="M", profile=None):
    return SimpleNamespaceById(account=account, name=name, profile=profile)


class SimpleNamespaceById(SimpleNamespace):
    __hash__, __eq__ = object.__hash__, object.__eq__


# Two games of six on the original server, from a recording: each player's 내공 and what the
# result board showed for it, the winner first; and the 내공 of the host, whose super room added
# half to its gain.
RECORDED = [
    ([(74933, 58), (74050, 37), (79234, 13), (78359, -13), (78163, -35), (76661, -56)], 79234),
    ([(74991, 58), (79247, 46), (78128, 9), (76605, -10), (74087, -30), (78346, -58)], 79247),
]


def changes(ratings: list[int]) -> list[int]:
    sides = {place: [rating] for place, rating in enumerate(ratings, 1)}
    return [change(rating, place, sides, left=False) for place, rating in enumerate(ratings, 1)]


class RatingTest(unittest.TestCase):
    def test_the_grades(self):
        self.assertEqual([grade(rating) for rating in (
            0, 999, 1000, 3500, 79999, 80000, 1_308_461)],
                         [0, 0, 1, 2, 24, 25, 25])
        self.assertEqual(GRADES[grade(11600)][0], "중수(중)")

    def test_the_recorded_games(self):
        for game, host in RECORDED:
            ratings = [rating for rating, _ in game]
            self.assertEqual([gain + (gain // 2 if rating == host and gain > 0 else 0)
                              for rating, gain in zip(ratings, changes(ratings))],
                             [gain for _, gain in game])

    def test_each_grade_has_its_rule(self):
        self.assertEqual(changes([0] * 6), [30, 25, 20, 15, 10, 5])             # all win
        self.assertEqual(changes([40_000] * 6), [55, 44, 33, 22, 11, -55])      # the last loses
        self.assertEqual(changes([75_000] * 6), [55, 33, 11, -11, -33, -55])    # half of them do
        self.assertEqual(changes([200_000, 70_000])[0], 1)                      # never nothing
        for rating, won, lost in ((0, 20, 5), (75_000, 33, -33)):              # teams
            sides = {1: [rating] * 3, 2: [rating] * 3}
            self.assertEqual([change(rating, place, sides, False) for place in sides], [won, lost])

    def test_leaving(self):
        for rating, loss in ((0, 0), (40_000, 56), (75_000, 56)):
            self.assertEqual(change(rating, 2, {1: [rating], 2: [rating]}, left=True),
                             -loss - LEAVE_LOSS)


@mock.patch.object(match, "SHORTEST_GAME", 0)
class MatchTest(unittest.TestCase):
    def setUp(self):
        self.lobby = Lobby()

    def players(self, *names: str, **profile) -> list:
        players = []
        for name in names:
            players.append(Player(name, profile=Profile(**deepcopy(profile))))
            self.lobby.players[name] = players[-1]
        return players

    def places(self, mode: Mode, teams: list[int], out: list) -> list[int]:
        """The places of the players of these teams, who went out in this order."""
        players = [Player("", "", "M", Profile()) for _ in teams]
        game = Match(mode, dict(zip(players, teams)), players[0])
        for index, figures in out:
            game.drop(players[index], figures)
        places = game.places()
        return [places[player] for player in players]

    def test_places(self):
        lost = Figures()
        # The last one in wins; one who leaves is out like the others.
        self.assertEqual(self.places(Mode.ITEMS, [0, 0, 0], [(1, lost), (0, None), (2, lost)]),
                         [2, 3, 1])
        self.assertEqual(self.places(Mode.ITEMS, [0, 0, 0], [(1, lost)]), [2, 3, 1])
        # A team has the place of its last player.
        self.assertEqual(self.places(Mode.NO_ITEMS, [1, 2, 1, 2],
                                     [(0, lost), (1, lost), (3, lost), (2, lost)]), [1, 2, 1, 2])
        # In a race those still in go by the blocks cleared, a team by all of its blocks.
        def ran(blocks): return Figures(still_in=True, cleared=blocks)
        self.assertEqual(self.places(Mode.RACE, [0, 0, 0, 0],
                                     [(3, lost), (0, ran(20)), (1, ran(40)), (2, ran(20))]),
                         [2, 1, 2, 3])
        self.assertEqual(self.places(Mode.RACE, [1, 1, 2, 2],
                                     [(0, ran(20)), (1, ran(25)), (2, ran(40)), (3, lost)]),
                         [1, 1, 2, 2])
        # A painting goes by the part done, then by time and skips.
        def painted(percent, time=0, skips=0):
            return Figures(percent=percent, time=time, skips=skips)
        self.assertEqual(self.places(Mode.PAINTING, [0, 0, 0, 0],
                                     [(0, painted(.5)), (1, painted(1, 9000, 1)),
                                      (2, painted(1, 9999, 0)), (3, None)]), [3, 2, 1, 4])

    def test_teams_have_to_clear_lines(self):
        def counts(mode: Mode, teams: list[int], *out: Figures | None) -> bool:
            players = [Player("", "", "M", Profile()) for _ in teams]
            game = Match(mode, dict(zip(players, teams)), players[0])
            for player, figures in zip(players, out):
                game.drop(player, figures)
            return not game.void

        two = Figures(lines=2)
        self.assertTrue(counts(Mode.ITEMS, [0, 0], two, Figures()))
        self.assertFalse(counts(Mode.ITEMS, [1, 2], two, Figures()))
        self.assertFalse(counts(Mode.ITEMS, [1, 2], two, None))
        self.assertTrue(counts(Mode.ITEMS, [1, 2], two, Figures(lines=1)))
        self.assertFalse(counts(Mode.RACE, [1, 2], two, Figures()))
        self.assertTrue(counts(Mode.RACE, [1, 2], two, Figures(cleared=1)))

    def test_booking(self):
        alice, bob, carol = players = self.players("alice", "bob", "carol")
        game = Match(Mode.NO_ITEMS, dict.fromkeys(players, 0), alice)
        self.assertEqual(game.book(self.lobby), [])
        game.drop(bob, Figures(lines=5, speed=40, attack_speed=10, max_combo=3))
        self.assertFalse(game.drop(bob, Figures()))             # only once
        self.assertEqual(game.book(self.lobby), [bob])          # its place is certain
        self.assertEqual((bob.profile.record.rating, bob.profile.record.speed,
                          bob.profile.points), (5, 40, START_POINTS + 4))
        game.drop(alice, None)
        self.assertEqual(game.book(self.lobby), [alice])
        self.assertFalse(game.over)
        game.drop(carol, Figures())
        self.assertEqual(game.book(self.lobby), [carol])
        self.assertTrue(game.over)
        self.assertEqual([(game.results[each].place, game.results[each].after.rating,
                           each.profile.record.wins, each.profile.record.losses)
                          for each in players], [(2, 0, 0, 1), (3, 5, 0, 1), (1, 15, 1, 0)])

    def test_a_race_is_booked_in_the_end(self):
        alice, bob = players = self.players("alice", "bob")
        game = Match(Mode.RACE, dict.fromkeys(players, 0), alice)
        game.drop(alice, Figures())
        self.assertEqual(game.book(self.lobby), [])
        game.drop(bob, Figures(still_in=True))
        self.assertEqual(game.book(self.lobby), [bob, alice])

    def test_bonuses(self):
        """A super room for its host, twice the 내공 won, the gold coin."""
        held = {code: Item(0, FOR_EVER) for code in ("T10006", "T10021", "T20039")}
        alice, bob = self.players("alice", "bob", items=held, emblem="T20039")
        game = Match(Mode.ITEMS, {alice: 0, bob: 0}, alice)
        game.drop(bob, Figures())
        game.drop(alice, Figures())
        game.book(self.lobby)
        won, lost = game.results[alice], game.results[bob]
        self.assertEqual((won.bonus, won.after.rating, won.points), (10, 10 * 2 + 10, 8))
        self.assertEqual((lost.bonus, lost.after.rating, lost.points), (0, 5 * 2, 6))

    def test_a_new_grade_and_a_full_day(self):
        alice, bob = self.players("alice", "bob", record=Record(rating=990), day=gibo.day(NOW),
                                  earned=DAILY_POINTS - 5)
        game = Match(Mode.ITEMS, {alice: 0, bob: 0}, bob)
        game.drop(bob, Figures())
        game.drop(alice, Figures())
        game.book(self.lobby)
        won = game.results[alice]
        self.assertEqual((won.after.grade, won.reward, won.points), (1, GRADE_REWARD, 5))
        self.assertEqual((alice.profile.points, alice.profile.earned),
                         (START_POINTS + GRADE_REWARD + 5, DAILY_POINTS))
        self.assertEqual(alice.profile.earn(20), 1)

    def test_tp_for_playing_the_game(self):
        profile = Profile()
        profile.update(PLAY_TP_FROM)
        active = Figures(lines=1)

        def finish(figures=active, mode=Mode.NO_ITEMS, began=PLAY_TP_FROM):
            return match.bring(profile, mode, 6, figures, 0, False, began=began).points

        self.assertEqual(finish(began=PLAY_TP_FROM - 1), 1)
        self.assertEqual(finish(None), 0)
        self.assertEqual(finish(Figures()), 1)
        self.assertEqual(finish(Figures(percent=0.009), Mode.PAINTING), 1)
        self.assertEqual(profile.play_games, 0)
        self.assertEqual(finish(), 11)
        self.assertEqual([finish() for _ in range(28)], [1] * 28)
        self.assertEqual(finish(Figures(cleared=1), Mode.RACE), 101)
        self.assertEqual([finish() for _ in range(9)], [1] * 9)
        self.assertEqual(finish(Figures(percent=0.01), Mode.PAINTING), 101)
        self.assertEqual([finish() for _ in range(19)], [1] * 19)
        self.assertEqual(finish(), 301)
        self.assertEqual(finish(), 1)
        profile.update(PLAY_TP_FROM + 86400)
        self.assertEqual(finish(began=PLAY_TP_FROM + 86400), 16)
        self.assertEqual(profile.play_games, 1)

    def test_a_week_of_play_and_a_missed_day(self):
        profile = Profile()
        for day, reward in enumerate((10, 15, 20, 25, 30, 40, 60, 10, 15)):
            began = PLAY_TP_FROM + day * 86400
            profile.update(began)
            for expected in (6 + reward, 6):
                result = match.bring(profile, Mode.ITEMS, 1, Figures(lines=1), 0, False, began=began)
                self.assertEqual(result.points, expected)
            profile = Profile.load(profile.dump(), began)
        began += 2 * 86400
        profile.update(began)
        result = match.bring(profile, Mode.ITEMS, 1, Figures(lines=1), 0, False, began=began)
        self.assertEqual((result.points, profile.play_streak), (16, 1))


class ProfileTest(unittest.TestCase):
    def have(self, profile: Profile, *codes: str) -> Profile:
        for code in codes:
            profile.add(PRODUCTS[code])
        return profile

    def test_a_school_is_kept(self):
        profile = Profile(school="서울고등학교", school_rank=7)
        profile.update(NOW)
        self.assertEqual(Profile.load(profile.dump(), profile.now), profile)
        self.assertEqual((Profile().school, Profile().school_rank), ("", 0))

    def test_what_a_product_brings(self):
        now, profile = NOW, Profile()
        profile.update(now)
        self.have(profile, "PF0HT10005D007", "PF0HT10005D007", "PP0HT10006D030",    # a pack
                  "PF0HT10020C001", "PF0HT10020C001", "PD0TT20062D000")
        self.assertAlmostEqual(profile.items["T10005"].end, now + 44 * 86400, delta=1)
        self.assertEqual((profile.items["T10020"].count, profile.items["T20062"].end),
                         (2, FOR_EVER))
        self.assertEqual(profile.points, START_POINTS + 2000)
        with self.assertRaises(Refused):
            self.have(profile, "PD0TT20062D000")                    # it has that for ever
        self.assertEqual(Profile.load(profile.dump(), profile.now), profile)
        self.assertFalse(profile.outdated(now))
        self.assertTrue(profile.outdated(now + 45 * 86400))
        self.assertEqual(sorted(Profile.load(profile.dump(), now + 45 * 86400).items),
                         ["T10020", "T20062"])

    def test_a_new_day(self):
        profile = Profile()
        profile.update(NOW)
        profile.count_room()
        profile.earn(30)
        self.assertFalse(profile.outdated(NOW))
        self.assertTrue(profile.outdated(NOW + 86400))
        profile.update(NOW + 86400)
        self.assertEqual((profile.rooms, profile.earned), (0, 0))

    def test_a_club(self):
        now, day = NOW, 86400
        free, royal = PRODUCTS["PM0HT10002D030"], PRODUCTS["PM0HT10001D030"]    # 5500 and 9900
        profile = Profile(points=15_000, now=now)
        self.have(profile, "PU0HT10003D030", "PF0HT10005D007")
        now += 15 * day                     # half of the first is left
        profile.update(now)
        refund = profile.refunds(free)["PU0HT10003D030"]
        self.assertAlmostEqual(refund, 3500, delta=1)
        profile.buy(free, 1)
        self.assertEqual((profile.points, profile.items, profile.effects, profile.room_host),
                         (15_000 - 5500 + refund + 1000, {}, {"T10003"}, True))
        now += 21 * day                          # 9 days are
        profile.update(now)
        self.assertEqual(profile.refunds(royal), {"PM0HT10002D030": 1650})
        profile.buy(royal, 1)
        self.assertEqual(sorted(profile.effects), ["T10003", "T10004", "T10005"])
        self.assertEqual(profile.payments[0].end, profile.payments[1].start)
        points = profile.points                                 # 5749 or 5750
        now += 31 * day                          # too few for a second month
        profile.update(now)
        self.assertEqual((profile.club, profile.effects, profile.points), ("", set(), points))
        profile.points = 30_000
        profile.update(now)
        self.assertEqual(profile.club, "")                      # it does not come back
        profile.buy(royal, 1)
        now += 61 * day
        profile.update(now)                                        # has been away for two
        self.assertEqual((len(profile.payments), profile.points), (5, 30_000 - 3 * 8400))
        self.assertEqual(Profile.load(profile.dump(), profile.now), profile)
        profile.leaving = True
        now += 30 * day
        profile.update(now)
        self.assertEqual((len(profile.payments), profile.club, profile.leaving), (5, "", False))

    def test_items_that_act_at_once(self):
        profile = self.have(Profile(), "PF0HT10017C001", "PF0HT10018C001")
        self.assertEqual((profile.record.rating, profile.record.best_grade, profile.items,
                          profile.points), (3000, 1, {}, START_POINTS + GRADE_REWARD))
        self.have(profile, "PF0HT10019C001")
        self.assertEqual((profile.record.rating, profile.record.best_grade), (0, 1))
        profile.record = Record(rating=500, best_grade=3, wins=5)
        self.have(profile, "PF0HT10016C001")
        self.assertEqual(profile.record, Record(rating=500, best_grade=3))

    def test_products_for_some_players(self):
        for code, no, yes in (
                ("PF0HT10018C001", dict(rating=73_000), dict(rating=72_999)),
                ("PF0HT10021H003", dict(rating=52_200), dict(rating=52_199)),
                ("PD0TT30056D030", dict(rating=79_999), dict(rating=80_000)),
                ("PD0TT20054D030", dict(losses=99), dict(losses=100)),
                ("PD0TT20016U000", dict(max_combo=12), dict(max_combo=13)),
                ("PD0TT30008U000", dict(wins=999), dict(wins=1000))):
            with self.subTest(code):
                with self.assertRaises(Refused):
                    self.have(Profile(record=Record(**no)), code)
                self.have(Profile(record=Record(**yes)), code)

    def test_slots(self):
        profile = Profile()
        for slots in [8, 12, 16] + [40] * 8:
            self.have(profile, "PI0TT90002U000") if slots < 40 else self.have(
                profile, *["PI0TT90002U000"] * 6)
            self.assertEqual(profile.slots(EMBLEM), slots)
        self.assertEqual(profile.slots(TITLE), 4)

    def test_paying(self):
        profile, product = Profile(points=1000), PRODUCTS["PF0HT10005D003"]     # 150
        profile.pay(product, 6)
        self.assertEqual(profile.points, 100)
        with self.assertRaises(Refused):
            profile.pay(product, 1)
        with self.assertRaises(Refused):                # these are only found in cubes
            Profile(points=10 ** 9).pay(CUBE[0], 1)

    def test_a_record(self):
        record = Record()
        for won in (True, True, False, True):
            record.count(won, combo=3)
        self.assertEqual((record.wins, record.losses, record.streak, record.best_streak,
                          record.max_combo), (3, 1, 1, 2, 3))
        for speed in (40, 60):
            record.measure(speed, speed / 4)
        self.assertEqual((record.speed, record.attack_speed), (50, 12.5))
        record = Record(speed=50, attack_speed=11, measured=200)
        record.measure(151, 22)
        self.assertEqual((record.speed, record.attack_speed), (51, 12))

    def test_missions(self):
        done = Record(max_combo=10, wins=1000)
        self.assertEqual([mission.done(done) for mission in MISSIONS.values()],
                         [True, False, True, False])


    def test_the_best_five(self):
        profile, bests = Profile(), defaultdict(list)
        for mode, result in ((0, 300), (0, 100), (0, 200), (0, 50), (0, 50), (0, 40),
                             (1, 9000), (1, 7000), (1, 0)):
            profile.solo_game(mode, result)
            bests[mode] = [value for value, _ in profile.solo[mode].top]
        self.assertEqual(bests, {0: [300, 200, 100, 50, 50], 1: [7000, 9000]})
        self.assertEqual([solo.plays for solo in profile.solo], [6, 3, 0])


class SiteTest(unittest.TestCase):
    """What the web site shows: schools, attendance, the day's ranking."""
    DAY = 86400

    def player(self, key, **values):
        return naegong.Player(key, key, key, profile=Profile(**values))

    def test_a_school(self):
        profile = Profile()
        profile.update(NOW)                                     # the first of January 2027
        profile.attend(500)                                     # before it is in a school
        profile.enter_school("high", "서울 고등학교")
        for kind, name in ("middle", "다른중학교"), ("kindergarten", "x"), ("high", ""):
            with self.assertRaises(Refused):
                profile.enter_school(kind, name)
        for gained in 300, -40, 20:
            profile.attend(gained)
        self.assertEqual(profile.schools, {"2027-01": {"high 서울 고등학교": 320}})
        profile.update(NOW + 31 * self.DAY)
        profile.enter_school("middle", "다른중학교")
        profile.attend(7)
        self.assertEqual(profile.schools["2027-02"], {"middle 다른중학교": 7})
        self.assertEqual(Profile.load(profile.dump(), profile.now), profile)

    def test_attendance(self):
        profile = Profile()
        for day in range(40):
            profile.update(NOW + day * self.DAY)
            profile.solo_game(0, 5)
            if day == 8:
                with self.assertRaises(Refused):
                    profile.take_attendance(10, "x")
            if day == 9:
                profile.take_attendance(10, "x")
                with self.assertRaises(Refused):
                    profile.take_attendance(10, "x")
        self.assertEqual([gift.code for gift in profile.gifts], ["PD0TT30065D030"])
        self.assertEqual((len(profile.days), len(profile.month)), (40, 9))
        profile.update(NOW + 70 * self.DAY)
        profile.attend()
        self.assertEqual(sorted({day[:7] for day in profile.days}), ["2027-02", "2027-03"])

    def test_rankings(self):
        month, day = "2027-01", "2027-01-02"
        a = self.player("a", school_kind="high", school="S", schools={month: {"high S": 500}},
                        days={day: naegong.profile.Day(3, 70, 0)}, record=Record(wins=5))
        b = self.player("b", school_kind="high", school="S", schools={month: {"high S": 900}},
                        record=Record(rating=30_000, wins=9))
        c = self.player("c", school_kind="high", school="T", schools={month: {"high S": 100}})
        d = self.player("d", school_kind="high", school="S")
        all = [a, b, c, d]
        self.assertEqual(ranks.schools(all, month)["high"], [
            ("high", "S", 15, 3, ["b", "a", "c"]), ("high", "T", 0, 1, [])])
        self.assertEqual(len(ranks.schools(all, month, now=False)["high"]), 1)
        self.assertEqual([(one.key, won) for one, won in ranks.students(all, month, "high", "S")],
                         [("b", 900), ("a", 500), ("c", 100), ("d", 0)])
        self.assertEqual([ranks.school_rank(all, month, one) for one in all], [2, 1, 0, 0])
        self.assertEqual(ranks.daily(all, day), [(a, 70)])
        self.assertEqual([ranks.figures(all, "wins", group) for group in range(3)],
                         [[(a, 5)], [(b, 9)], []])


class BookTest(unittest.TestCase):
    """What the records give is what the players had as they played."""
    KEYS = [f"{number:064x}" for number in range(8)]
    GOODS = ["PF0HT10005D003", "PF0HT10018C001", "PF0TT10015C001", "PF0HT10019C001",
             "PF0HT10016C001", "PM0HT10002D030", "PM0HT10001D030", "PP0HT10006D030",
             "PF0HT10021H003", "PD0TT20039D007", "PD0TT20062D000", "PF0HT10020C001"]

    def setUp(self):
        self.book, self.lobby, self.records = Book(), Lobby(), []

    def deed(self, number, words, now=None):
        record = gibo.Record("deed", now or self.lobby.now, "0" * 64, [
            gibo.Seat(1, 0, self.KEYS[number], "-", "x")], deed=words, seal="0" * 128)
        record.write()
        self.records.append(record)
        return self.book.count(record)

    def enter(self, *names):
        for number, name in enumerate(names):
            self.assertTrue(self.deed(number, f"enter M {name}"))
            self.assertTrue(self.deed(number, f"name {name}"))
            self.lobby.players[number] = Player(number, name, profile=deepcopy(
                self.book.players[self.KEYS[number]].profile))

    def play(self, dice, mode, teams, host):
        """A game on the server, with its record."""
        self.lobby.now += dice.randrange(5, 40000)
        start, those = self.lobby.now, dice.sample(list(self.lobby.players.values()), len(teams))
        for player in those:
            player.profile.update(self.lobby.now)
        with mock.patch.object(match.time, "monotonic", lambda: self.lobby.now):
            game = Match(mode, dict(zip(those, teams)), those[0] if host else None)
            game.events = self.book.events_at(start)
            seats = {player: gibo.Seat(number, team, self.KEYS[player.account], "-", player.name)
                     for number, (player, team) in enumerate(zip(those, teams), 1)}
            for player in dice.sample(those, len(those)):
                self.lobby.now += dice.randrange(1, 60)
                seat = seats[player]
                seat.ms, figures = (self.lobby.now - start) * 1000, None
                seat.how = "left"
                if dice.random() < .8:
                    seat.how, seat.lines = "stay", dice.randrange(9)
                    seat.speed, seat.attack = dice.randrange(99999), dice.randrange(9999)
                    seat.combo, seat.sent = dice.randrange(15), dice.randrange(50)
                    figures = Figures(mode is Mode.RACE and dice.random() < .6, seat.lines,
                                      seat.speed / 1000, seat.sent, seat.attack / 1000, seat.combo)
                    if mode is Mode.RACE:
                        figures.cleared = seat.score = dice.randrange(5)
                    if mode is Mode.PAINTING:
                        seat.score = dice.randrange(100)
                        figures.percent = seat.score / 100
                game.drop(player, figures)
                certain = game.book(self.lobby, began=start)
                if certain and not game.over:
                    self.same_so_far(game, seats, start)
        for player, place in game.places().items():
            seats[player].place = place
        record = gibo.Record(gibo.MODES[list(Mode).index(mode)], start, "0" * 64,
                             list(seats.values()), int(host), ms=(self.lobby.now - start) * 1000,
                             seal="0" * 128)
        gibo.parse(record.write())
        self.records.append(record)
        self.assertEqual(self.book.count(record), not game.void)

    def same_so_far(self, game, seats, start):
        """Those that are out have what they will have when the record is whole."""
        for player, place in game.places().items():
            seats[player].place = place
        record = gibo.Record(gibo.MODES[list(Mode).index(game.mode)], start, "0" * 64,
                             list(seats.values()), int(game.host is not None),
                             ms=(self.lobby.now - start) * 1000)
        book = deepcopy(self.book)
        book.count(record, {seats[player].seat for player in game.results})
        for player in game.teams:
            counted = book.players[self.KEYS[player.account]].profile
            self.assertEqual((counted.record, counted.points),
                             (player.profile.record, player.profile.points))

    def same(self):
        for number, player in self.lobby.players.items():
            counted, live = self.book.players[self.KEYS[number]].profile, player.profile
            now = max(counted.now, live.now)
            counted.update(now)
            live.update(now)
            self.assertEqual(counted, live)

    def test_games_and_deeds(self):
        self.enter("alice", "bob", "carol", "dave", "erin", "frank", "grace", "heidi")
        for number in range(8):
            rating = (0, 900, 29000, 39000, 52000, 69990, 72900, 90000)[number]
            for profile in (self.book.players[self.KEYS[number]].profile,
                            self.lobby.players[number].profile):
                profile.record.rating, profile.points = rating, 20000
                profile.record.best_grade = grade(rating)
        dice = random.Random(1)
        for turn in range(1500):
            if turn % 100 == 0:
                begin = self.lobby.now + 1
                self.assertTrue(self.deed(0, f"event {('tp', 'rating')[turn // 100 % 2]} 2 "
                                             f"{begin} {begin + 500_000}"))
            teams = dice.choice([[0, 0], [0] * 3, [0] * 6, [1, 2], [1, 1, 2, 2], [1, 2, 3, 0],
                                 [1, 1, 1, 2, 2, 2]])
            self.play(dice, dice.choice(list(Mode)), teams, dice.random() < .8)
            number, code = dice.randrange(8), dice.choice(self.GOODS)
            player, many, done = self.lobby.players[number], dice.randrange(1, 4), True
            self.lobby.now += 1
            tried = deepcopy(player.profile)
            tried.update(self.lobby.now)
            try:
                tried.buy(PRODUCTS[code], many)
            except Refused:
                done = False
            else:
                tried.update(self.lobby.now)
                player.profile = tried
            self.assertEqual(self.deed(number, f"buy {code} {many}"), done)
            self.same()
        self.assertGreater(len({each.profile.record.grade for each in
                                self.lobby.players.values()}), 3)

    def test_the_order_in_which_records_come_does_not_matter(self):
        self.enter("alice", "bob", "carol")
        dice = random.Random(2)
        for _ in range(30):
            self.play(dice, Mode.NO_ITEMS, [0, 0, 0], True)
        dice.shuffle(self.records)
        again = Book()
        for record in naegong.counting(self.records):
            again.count(record)
        self.assertEqual(again.players, self.book.players)

    def test_names(self):
        self.assertTrue(self.deed(0, "enter F alice"))
        self.assertFalse(self.deed(0, "enter F alice2"))
        self.assertFalse(self.deed(1, "enter M alice"))
        self.assertTrue(self.deed(1, "enter M bob"))
        self.assertTrue(self.deed(0, "name alice"))
        self.assertFalse(self.deed(1, "name alice"))
        self.assertTrue(self.deed(1, "name Bob"))
        self.assertFalse(self.deed(0, "name carol"))            # there is an item for it
        self.assertTrue(self.deed(0, "grant-item PF0HT10020C001"))
        self.assertFalse(self.deed(0, "name Bob"))
        self.assertTrue(self.deed(0, "name carol"))
        self.assertEqual(self.book.names, {"carol": self.KEYS[0], "@alice": self.KEYS[0],
                                           "Bob": self.KEYS[1], "@bob": self.KEYS[1]})
        alice = self.book.players[self.KEYS[0]]
        self.assertEqual((alice.gender, alice.names, alice.profile.items),
                         ("F", ["@alice", "carol"], {}))

    def test_friends(self):
        self.enter("alice", "bob")
        alice, bob = (self.book.players[key] for key in self.KEYS[:2])
        self.assertFalse(self.deed(0, f"friend {self.KEYS[0]}"))
        self.assertFalse(self.deed(0, f"friend {self.KEYS[2]}"))
        self.assertTrue(self.deed(0, f"friend {self.KEYS[1]}"))
        self.assertFalse(self.deed(0, f"friend {self.KEYS[1]}"))
        self.assertTrue(self.deed(1, f"friend {self.KEYS[0]}"))
        self.assertEqual((alice.friends, bob.friends), ({bob.key}, {alice.key}))
        self.assertTrue(self.deed(1, f"part {self.KEYS[0]}"))
        self.assertEqual((alice.friends, bob.friends), (set(), set()))

    def test_gifts(self):
        self.enter("alice", "bob")
        alice, bob = (self.book.players[key] for key in self.KEYS[:2])
        self.assertFalse(self.deed(0, f"give PF0HT10005D003 7 {self.KEYS[1]} 안녕"))     # 1050 TP
        self.assertTrue(self.deed(0, f"give PF0HT10005D003 2 {self.KEYS[1]} 안녕 bob"))
        self.assertEqual((alice.profile.points, [(gift.sender, gift.message) for gift in
                                                 bob.profile.gifts]),
                         (START_POINTS - 300, [("alice", "안녕 bob")] * 2))
        gift = bob.profile.gifts[0].id
        self.assertFalse(self.deed(0, f"take {gift}"))
        self.assertTrue(self.deed(1, f"take {gift}"))
        self.assertFalse(self.deed(1, f"take {gift}"))
        self.assertEqual(list(bob.profile.items), ["T10005"])

    def test_other_deeds(self):
        self.enter("alice")
        alice = self.book.players[self.KEYS[0]]
        for words, done in (
                ("open", False), ("grant-cubes 1", True), ("open", False),
                ("buy PF0TT10015C001 1", True), ("open", True), ("open", False),
                ("buy PF0HT10005D003 99", False), ("buy PF0HT10005D003 0", False),
                ("buy PX 1", False), ("fly", False), ("wear T20000 -", True),
                ("wear T20062 -", False), ("grant-item PD0TT20062D000", True),
                ("wear T20062 -", True), ("drop T20062", True), ("drop T20062", False),
                ("guild Night Owls", True), ("school 7 Seoul High", True), ("room", True),
                ("leave", True), ("stay", True), ("grant-tp 500", True)):
            self.assertEqual(self.deed(0, words), done, words)
        own = alice.profile
        self.assertEqual((own.guild, own.school, own.school_rank, own.rooms, own.emblem,
                          len(own.gifts), own.cubes),
                         ("Night Owls", "Seoul High", 7, 1, "T20000", 1, 0))

    def test_an_event(self):
        """What begins in its time brings more, and nothing else does."""
        self.enter("alice", "bob")
        begin, end = NOW + 3600, NOW + 7200
        for words, done in ((f"tp 2 {NOW - 9} {end}", False), (f"tp 2 {end} {begin}", False),
                            (f"tp 1 {begin} {end}", False), (f"luck 2 {begin} {end}", False),
                            (f"tp 3 {begin} {end}", True), (f"tp 2 {begin} {end}", True),
                            (f"rating 2 {begin} {end}", True)):
            self.assertEqual(self.deed(0, f"event {words}"), done, words)
        brought, last = [], (0, START_POINTS)
        for time in begin - 1, begin, end - 1, end:
            self.assertTrue(self.book.count(gibo.Record("items", time, "0" * 64, [
                gibo.Seat(place, 0, self.KEYS[place - 1], "-", "x", place=place, ms=60000)
                for place in (1, 2)], ms=60000)))
            own = self.book.players[self.KEYS[0]].profile
            brought.append((own.record.rating - last[0], own.points - last[1]))
            last = own.record.rating, own.points
        self.assertEqual(brought, [(10, 6), (20, 18), (20, 18), (10, 6)])

    def test_the_goods_of_events(self):
        self.enter("alice")
        self.assertFalse(self.deed(0, "buy PD0TT20034U000 1"))
        self.assertTrue(self.deed(0, "grant-item PD0TT20034U000"))
        self.assertTrue(self.deed(0, "wear T20034 -"))

    def test_single_mode(self):
        self.enter("alice")
        for mode, ms, lines, score in (("marathon", 90000, 0, 700), ("forty", 41000, 40, 0),
                                       ("forty", 20000, 12, 0), ("ultra", 120000, 0, 90)):
            record = gibo.Record(mode, NOW, "0" * 64, [gibo.Seat(
                1, 0, self.KEYS[0], "-", "alice", ms=ms, lines=lines, score=score, place=1)], ms=ms,
                seal="0" * 128)
            self.assertTrue(self.book.count(gibo.parse(record.write())))
        self.assertEqual([(solo.plays, solo.top) for solo in
                          self.book.players[self.KEYS[0]].profile.solo],
                         [(1, [[700, "2027.01.01"]]), (2, [[41000, "2027.01.01"]]),
                          (1, [[90, "2027.01.01"]])])


if __name__ == "__main__":
    unittest.main()
