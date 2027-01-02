"""naegong (내공): what games and deeds make of the players, by RULES.md. It is counted from gibo
records, so that whoever has the same records has the same ranking."""
import re
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, field

import gibo

from . import match
from .goods import HAMMER, NICKNAME_CHANGE, PRODUCTS
from .match import Event, Figures, Match, Mode, Result, bring
from .profile import Profile, Refused
from .rating import GRADES, change, grade

__all__ = ("GRADES", "Book", "Event", "Figures", "Match", "Mode", "Player", "Profile", "Refused",
           "Result", "change", "counting", "grade")

MODES = dict(zip(gibo.MODES, Mode))
COUNT = re.compile("[1-9][0-9]{0,8}")
TIME = "[0-9]{10}"


@dataclass
class Player:
    key: str
    account: str = ""
    name: str = ""                          # the nickname; "" until it has chosen one
    gender: str = "M"
    friends: set = field(default_factory=set)       # whom it has asked; they are if both have
    profile: Profile = field(default_factory=Profile)

    @property
    def names(self) -> list[str]:
        """What nobody else can have: its account as @alice, its nickname as it is."""
        return [f"@{self.account}"] * bool(self.account) + [self.name] * bool(self.name)


class Book:
    """Everyone, as far as the records go that it has counted."""

    def __init__(self):
        self.players: dict[str, Player] = {}        # by key
        self.names: dict[str, str] = {}             # the key that has one of Player.names
        self.events: list[Event] = []

    def player(self, key: str, now: float) -> Player:
        """As it is then. Time does not go back: a game counts from its start, and ends later."""
        player = self.players.setdefault(key, Player(key))
        player.profile.update(max(now, player.profile.now))
        return player

    def count(self, record: gibo.Record, out: set[int] | None = None) -> bool:
        """One more, in the order of counting(). Whether it has changed anything. Of a game that
        still goes on only the seats count that are out, as their places are certain."""
        if record.mode == "deed":
            try:
                self.deed(record)
            except Refused:
                return False
            return True
        if record.mode in gibo.SINGLE:
            seat, = record.seats
            self.player(seat.key, record.time + record.ms // 1000).profile.solo_game(
                gibo.SINGLE.index(record.mode),
                seat.score if record.mode != "forty" else seat.ms if seat.lines >= 40 else 0)
            return True
        return self.game(record, out)

    def game(self, record: gibo.Record, out: set[int] | None) -> bool:
        ratings, sides = {}, defaultdict(list)
        for seat in record.seats:
            ratings[seat.key] = self.player(seat.key, record.time).profile.record.rating
            sides[seat.place].append(ratings[seat.key])
        mode, counts, events = MODES[record.mode], not void(record), self.events_at(record.time)
        for seat in record.seats:
            ms = record.ms
            if mode not in (Mode.RACE, Mode.PAINTING):      # its place was certain before the end
                ms = max(other.ms for other in record.seats if other is seat
                         or seat.team and other.team == seat.team)
            profile = self.player(seat.key, record.time + ms // 1000).profile
            profile.cubes += seat.cube
            if counts and (out is None or seat.seat in out):
                left = seat.how == "left"
                figures = None if left else Figures(
                    lines=seat.lines, speed=seat.speed / 1000, attack_lines=seat.sent,
                    attack_speed=seat.attack / 1000, max_combo=seat.combo,
                    cleared=seat.score, percent=seat.score / 100)
                gain = change(ratings[seat.key], seat.place, sides, left)
                bring(profile, mode, seat.place, figures, gain, seat.seat == record.host, events,
                      began=record.time)
        return counts

    def events_at(self, time: int) -> list[Event]:
        """For a game that begins then, and so is counted after their deeds."""
        return [event for event in self.events if event.begin <= time < event.end]

    def deed(self, record: gibo.Record) -> None:
        """What a player does between games: all of it, or nothing."""
        seat, = record.seats
        player = self.player(seat.key, record.time)
        profile, word, _, rest = deepcopy(player.profile), *record.deed.partition(" ")
        words, name = rest.split(" "), player.name
        match word, words:
            case "enter", [("M" | "F") as gender, account] if not player.account:
                self.free(f"@{account}")
                player.gender, player.account = gender, account
                self.names[f"@{account}"] = seat.key
            case "name", [name]:
                self.free(name)
                if player.name:
                    profile.spend(NICKNAME_CHANGE)
            case "friend", [key] if key in self.players and key not in (seat.key, *player.friends):
                player.friends.add(key)
            case "part", [key] if key in self.players:
                player.friends.discard(key)
                self.players[key].friends.discard(seat.key)
            case "buy", [code, number]:
                profile.buy(product(code), count(number))
            case "give", [code, number, key, *message]:
                if not product(code).gift or key not in self.players:
                    raise Refused
                profile.pay(product(code), count(number))
                receiver = profile if key == seat.key else self.player(key, record.time).profile
                for _ in range(count(number)):
                    receiver.give(code, player.name, " ".join(message))
            case "take", [gift]:
                profile.use_gift(count(gift, "[0-9]{1,20}"))
            case "open", [""]:
                if HAMMER not in profile.items:
                    raise Refused
                profile.open_cube(player.name, int(gibo.hash(record.text)[:16], 16))
            case "wear", [emblem, title]:
                profile.wear(emblem, title.strip("-"))
            case "drop", [code] if code[:2] in ("T2", "T3") and code in profile.items:
                del profile.items[code]
            case ("leave" | "stay"), [""]:
                profile.leaving = word == "leave"
            case "room", [""]:
                profile.count_room()
            case "guild", _:
                profile.guild = rest
            case "school", [rank, *school]:
                profile.school = " ".join(school)
                profile.school_rank = count(rank, "[0-9]{1,9}")
                profile.school_kind = ""
            case "enrol", [kind, *school]:
                profile.enter_school(kind, " ".join(school))
            case "attend", [days]:
                profile.take_attendance(count(days), player.name)
            case ("post" | "reply" | "like" | "hide" | "vote" | "poll" | "remove"), _ if name:
                pass                        # for the boards, which gate has
            case "event", [("rating" | "tp") as what, times, begin, end]:
                event = Event(what, count(times, "[2-9]"), count(begin, TIME), count(end, TIME))
                if not record.time < event.begin < event.end:       # what has been stays as it is
                    raise Refused
                self.events.append(event)
            case "grant-tp", [amount]:
                profile.points += count(amount)
            case "grant-cubes", [amount]:
                profile.cubes += count(amount)
            case "grant-item", [code]:
                profile.add(product(code))
            case _:
                raise Refused
        profile.update(profile.now)
        if name != player.name:
            self.names.pop(player.name, None)
            self.names[name] = seat.key
        player.name, player.profile = name, profile

    def free(self, name: str) -> None:
        """Somebody has it already, maybe since a place was out of reach: first come, first
        served. The other is asked for another name when it comes again."""
        if not name or name in self.names:
            raise Refused


def product(code: str):
    if code not in PRODUCTS:
        raise Refused
    return PRODUCTS[code]


def count(number: str, form=COUNT) -> int:
    if not re.fullmatch(form, number):
        raise Refused
    return int(number)


def void(record: gibo.Record) -> bool:
    """As Match.void has it."""
    stayed = [seat for seat in record.seats if seat.how != "left"]
    return record.ms < match.SHORTEST_GAME * 1000 or (
        all(seat.team for seat in record.seats)
        and sum(seat.lines for seat in stayed) <= len(record.seats)
        and not (record.mode == "race" and any(seat.score for seat in stayed)))


def counting(records) -> list[gibo.Record]:
    """Those that count, in their order: sealed, and in one way only."""
    merged = gibo.merge(records)
    twice = gibo.disputed(merged)
    return sorted((record for record in merged if record.seal and record.id not in twice),
                  key=lambda record: (record.time, record.id))
