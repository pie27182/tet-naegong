"""What the server keeps of a player."""
import json
import time
from bisect import bisect_right
from dataclasses import dataclass, field, replace
from itertools import accumulate

import gibo

from .settings import (ATTENDANCE, CLUB_LEAST, DAILY_POINTS, DAILY_ROOMS, GIFT_DAYS, GRADE_REWARD,
                       PLAY_TP, SCHOOL_DAYS, START_POINTS, STREAK_TP)
from .goods import (ADDED_RATING, CUBE, EMBLEM, GRADE_EMBLEM, HAMMER, LIMITS, NO_RATING,
                    PRODUCTS, RECORD_ERASER, ROOM_HOSTS, SLOTS, THIRTY_DAYS, TITLE, Product)
from .missions import MISSION_OF, MISSIONS
from .rating import grade

MARATHON, FORTY_LINES, ULTRA = range(3)     # the Single Modes
FOR_EVER = 4102412399           # the end of 2099 in Korea
SCHOOLS = ("elementary", "middle", "high", "university")


class Refused(Exception):
    """The player may not have this."""


@dataclass
class Item:
    start: float = 0
    end: float = 0              # when it runs out; 0: when its uses do
    count: int = 0              # uses, or how many the player has of one that lasts for ever


@dataclass
class Gift:
    id: int
    code: str                   # a product's
    sender: str                 # the player itself for one from the game
    message: str
    received: float


@dataclass
class Payment:
    """For the 30 days of a club."""
    code: str                   # a product's
    start: float
    end: float
    price: int
    refund: int                 # so much of the price was there already


@dataclass
class Record:
    """The multiplayer record."""
    rating: int = 0
    best_grade: int = 0
    wins: int = 0
    losses: int = 0
    streak: int = 0
    best_streak: int = 0
    max_combo: int = 0
    speed: float = 0            # lines a minute (평속) and lines sent a minute (공속), on
    attack_speed: float = 0     # average over the games
    measured: int = 0           # that counted for it

    @property
    def grade(self) -> int:
        return grade(self.rating)

    @property
    def plays(self) -> int:
        return self.wins + self.losses

    def count(self, won: bool, combo: int = 0) -> None:
        """One more game."""
        self.wins += won
        self.losses += not won
        self.streak = self.streak + 1 if won else 0
        self.best_streak = max(self.streak, self.best_streak)
        self.max_combo = max(combo, self.max_combo)

    def measure(self, speed: float, attack_speed: float) -> None:
        """One more game for the averages, which go over the last 100 and the last 10."""
        for name, value, most in ("speed", speed, 100), ("attack_speed", attack_speed, 10):
            games = min(self.measured, most)
            setattr(self, name, (getattr(self, name) * games + value) / (games + 1))
        self.measured += 1


@dataclass
class Solo:
    """The games of one Single Mode."""
    plays: int = 0
    top: list = field(default_factory=list)     # the five best: [score or time, date]


@dataclass
class Day:
    """What a player did on a day."""
    games: int = 0
    gained: int = 0             # the 내공 won in games, without what was lost
    rating: int = 0             # after the last one


@dataclass
class Profile:
    points: int = START_POINTS
    items: dict[str, Item] = field(default_factory=dict)
    emblem: str = GRADE_EMBLEM  # the ones it shows
    title: str = ""
    guild: str = ""             # its name; whoever has the same is in it, too
    school: str = ""            # its name; "" when no school
    school_rank: int = 0        # in it; 0 when not ranked. Of a school that has a kind it is not
                                # here: ranks.py counts it
    school_kind: str = ""       # one of SCHOOLS, if the player has entered it on the web site
    school_since: float = 0
    schools: dict[str, dict[str, int]] = field(default_factory=dict)
                                # the 내공 won for each school ("high 서울고등학교"), by month
    days: dict[str, Day] = field(default_factory=dict)      # with a game, this month and the last
    attended: list[str] = field(default_factory=list)       # gifts taken for them: "2027-01 10"
    record: Record = field(default_factory=Record)
    solo: list[Solo] = field(default_factory=lambda: [Solo(), Solo(), Solo()])
    cubes: int = 0              # Happy Cubes to open
    gifts: list[Gift] = field(default_factory=list)
    payments: list[Payment] = field(default_factory=list)
    club: str = ""              # the product of the club that it is in
    leaving: bool = False       # that one, once the days paid are over
    day: str = ""               # the day of these two:
    rooms: int = 0              # rooms created
    earned: int = 0             # TP from games
    now: float = field(default=0, compare=False)        # when this is how it stands
    play_day: str = ""          # the day the last game with progress began
    play_games: int = 0
    play_streak: int = 0

    @classmethod
    def load(cls, text: str, now: float) -> "Profile":
        saved = json.loads(text)
        profile = cls(**saved)
        if saved:               # nothing is for a new player
            profile.record = Record(**profile.record)
            profile.items = {code: Item(**item) for code, item in profile.items.items()}
            profile.gifts = [Gift(**gift) for gift in profile.gifts]
            profile.payments = [Payment(**payment) for payment in profile.payments]
            profile.solo = [Solo(**solo) for solo in profile.solo]
            profile.days = {day: Day(**each) for day, each in profile.days.items()}
        profile.update(now)
        return profile

    def dump(self) -> str:
        return json.dumps(self, default=vars)

    def outdated(self, now: float) -> bool:
        """Whether something has run out by now, or a day begun."""
        fresh = replace(self)
        fresh.update(now)
        return fresh != self

    def update(self, now: float) -> None:
        """Pay again for a club, drop what has run out, and begin a new day."""
        self.now, today = now, gibo.day(int(now))
        while self.club and self.payments[-1].end <= now:
            try:
                if self.leaving:
                    raise Refused
                self._pay_club(PRODUCTS[self.club], self.payments[-1].end)
            except Refused:
                self.club, self.leaving = "", False
        self.items = {code: item for code, item in self.items.items()
                      if item.count > 0 or item.end > now}
        self.gifts = [gift for gift in self.gifts if gift.received > now - GIFT_DAYS * 86400]
        if self.emblem not in self.items:
            self.emblem = GRADE_EMBLEM
        if self.title not in self.items:
            self.title = ""
        if self.day != today:
            self.day, self.rooms, self.earned = today, 0, 0

    def attend(self, gained: int = 0) -> None:
        """A game is over that brought so much 내공: the day counts, and the school has its part."""
        months = sorted({day[:7] for day in (*self.days, self.day)})[-2:]
        self.days = {day: each for day, each in self.days.items() if day[:7] in months}
        today = self.days.setdefault(self.day, Day())
        today.games += 1
        today.gained += max(gained, 0)
        today.rating = self.record.rating
        if self.school_kind and gained > 0:
            won = self.schools.setdefault(self.day[:7], {})
            school = f"{self.school_kind} {self.school}"
            won[school] = won.get(school, 0) + gained

    @property
    def month(self) -> dict[str, Day]:
        """The days with a game of this month."""
        return {day: each for day, each in self.days.items() if day[:7] == self.day[:7]}

    def take_attendance(self, days: int, name: str) -> None:
        """The gift for so many days of this month."""
        gift = f"{self.day[:7]} {days}"
        if days not in ATTENDANCE or len(self.month) < days or gift in self.attended:
            raise Refused
        self.attended = [*self.attended, gift][-2 * len(ATTENDANCE):]
        self.give(ATTENDANCE[days], name)

    def enter_school(self, kind: str, name: str) -> None:
        if (kind not in SCHOOLS or not name or (kind, name) == (self.school_kind, self.school)
                or self.school_since and self.now < self.school_since + SCHOOL_DAYS * 86400):
            raise Refused
        self.school_kind, self.school, self.school_rank = kind, name, 0
        self.school_since = self.now

    @property
    def effects(self) -> set[str]:
        """The items that work for it: its own and those of its club."""
        return {*self.items, *(PRODUCTS[self.club].items if self.club else ())}

    @property
    def room_host(self) -> bool:
        """Whether an item lets it create any number of rooms a day."""
        return not ROOM_HOSTS.isdisjoint(self.effects)

    @property
    def may_create_room(self) -> bool:
        return self.room_host or self.rooms < DAILY_ROOMS

    def count_room(self) -> None:
        self.rooms += not self.room_host

    def slots(self, kind: str) -> int:
        """For emblems or titles."""
        extra = self.items.get(SLOTS[kind], Item())
        return min(4 + 4 * extra.count, 40)

    def add_rating(self, change: int) -> int:
        """Change the 내공; the TP that a new grade brought."""
        record = self.record
        record.rating = max(record.rating + change, 0)
        reward = GRADE_REWARD * max(record.grade - record.best_grade, 0)
        record.best_grade = max(record.grade, record.best_grade)
        self.points += reward
        return reward

    def earn(self, points: int) -> int:
        """TP from a game, as far as the day's goal allows; how much it was."""
        points = min(points, max(DAILY_POINTS - self.earned, 1))
        self.earned += points
        self.points += points
        return points

    def play_bonus(self, began: int) -> int:
        day = gibo.day(began)
        if self.play_day != day:
            previous = self.play_streak if self.play_day == gibo.day(began - 86400) else 0
            self.play_streak = previous % len(STREAK_TP) + 1
            self.play_day, self.play_games = day, 0
        self.play_games += 1
        return STREAK_TP[self.play_streak - 1] if self.play_games == 1 else PLAY_TP.get(self.play_games, 0)

    def pay(self, product: Product, quantity: int) -> None:
        if product.price * quantity > self.points or product.tab in ("events", "cube"):
            raise Refused
        self.points -= product.price * quantity

    def buy(self, product: Product, quantity: int) -> None:
        """For itself."""
        if product.club:
            self.join(product)
            return
        self.pay(product, quantity)
        for _ in range(quantity):
            self.add(product)

    def refunds(self, product: Product) -> dict[str, int]:
        """What joining a club brings back, by product: the days left of the club before it
        and of the items that it has too, at the price of 30."""
        if not product.club:
            return {}
        ends = {THIRTY_DAYS[code]: self.items[code].end
                for code in product.items if code in self.items}
        if self.club:
            ends[self.club] = self.payments[-1].end
        return {code: int(PRODUCTS[code].price * (end - self.now) / PRODUCTS[code].seconds)
                for code, end in ends.items()}

    def join(self, product: Product) -> None:
        """Enter a club, which ends what it replaces."""
        now = self.now
        refund = min(sum(self.refunds(product).values()), product.price - CLUB_LEAST)
        if self.club:
            self.payments[-1].end = now
        self.items = {code: item for code, item in self.items.items()
                      if code not in product.items}
        self.club, self.leaving = product.code, False
        self._pay_club(product, now, refund)

    def _pay_club(self, product: Product, start: float, refund: int = 0) -> None:
        if product.price - refund > self.points:
            raise Refused
        self.points += product.points + refund - product.price
        self.payments = [*self.payments, Payment(
            product.code, start, start + product.seconds, product.price, refund)]

    def add(self, product: Product) -> None:
        """Have a product; what comes with it goes into the inventory or acts at once."""
        self.points += product.points
        for code in product.items:
            if (code in LIMITS and not LIMITS[code](self.record)
                    or code in MISSION_OF and not MISSIONS[MISSION_OF[code]].done(self.record)):
                raise Refused
            if code in ADDED_RATING:
                self.add_rating(ADDED_RATING[code])
            elif code == NO_RATING:
                self.record.rating = 0
            elif code == RECORD_ERASER:
                self.record = Record(self.record.rating, self.record.best_grade)
            else:
                self._keep(code, product)

    def _keep(self, code: str, product: Product) -> None:
        now = self.now
        item = self.items.setdefault(code, Item(now))
        if item.end == FOR_EVER and code not in SLOTS.values():
            raise Refused
        if product.seconds:
            item.end = max(item.end, now) + product.seconds
        else:
            item.count += product.uses or 1
            item.end = 0 if product.uses else FOR_EVER

    def wear(self, emblem: str, title: str) -> None:
        """Show these; "" is no title."""
        for code, kind, always in (emblem, EMBLEM, GRADE_EMBLEM), (title, TITLE, ""):
            if code != always and (code not in self.items or not code.startswith(kind)):
                raise Refused
        self.emblem, self.title = emblem, title

    def spend(self, code: str) -> None:
        """One use of an item."""
        if code not in self.items:
            raise Refused
        self.items[code].count -= 1

    def give(self, code: str, sender: str, message: str = "") -> None:
        """Put a product into the gift box."""
        number = max([int(self.now) * 10**9, *(gift.id + 1 for gift in self.gifts)])
        self.gifts.append(Gift(number, code, sender, message, self.now))

    def use_gift(self, number: int) -> None:
        gift = next((gift for gift in self.gifts if gift.id == number), None)
        if gift is None:
            raise Refused
        self.gifts.remove(gift)
        self.add(PRODUCTS[gift.code])

    def open_cube(self, name: str, drawn: int) -> str:
        """Break a Happy Cube with a hammer; the product in it, which goes to the gift box.
        A number that nobody knew before draws it.
        The dearer, the rarer: the original's odds are not known."""
        if not self.cubes:
            raise Refused
        self.spend(HAMMER)
        self.cubes -= 1
        chances = list(accumulate(10**6 // product.price for product in CUBE))
        prize = CUBE[bisect_right(chances, drawn % chances[-1])]
        self.give(prize.code, name)
        return prize.code

    def solo_game(self, mode: int, result: int) -> None:
        """A Single Mode game is over; result 0: the forty lines were not cleared."""
        solo = self.solo[mode]
        solo.plays += 1
        self.attend()
        if result:
            solo.top = sorted([*solo.top, [result, time.strftime(
                "%Y.%m.%d", time.gmtime(self.now + 9 * 3600))]],
                              reverse=mode != FORTY_LINES)[:5]
