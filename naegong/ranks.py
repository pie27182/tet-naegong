"""The rankings of the original's web site that go by days and months: schools (학교대항전), the day's
(일일랭킹) and those of speed, attack and wins. They take the players of a Book."""
from collections import defaultdict
from typing import NamedTuple

from .profile import SCHOOLS, Profile
from .rating import HERO, KING

SHARE = 100                     # a school has a hundredth of the 내공 that its players win
MVPS = 3
GROUPS = (0, HERO, KING)        # the lowest grades of those who are ranked together


class School(NamedTuple):
    kind: str
    name: str
    points: float
    members: int
    best: list[str]             # the players who won most for it


def students(players, month: str, kind: str, name: str) -> list[tuple]:
    """(player, 내공 won for the school in that month), the best first. Those who are in it now
    and have won nothing come last."""
    school = f"{kind} {name}"
    won = [(player, player.profile.schools.get(month, {}).get(school, 0)) for player in players
           if player.name and (school in player.profile.schools.get(month, {})
                               or is_in(player.profile, kind, name))]
    return sorted(won, key=lambda one: (-one[1], one[0].name))


def is_in(profile: Profile, kind: str, name: str) -> bool:
    return bool(kind) and (profile.school_kind, profile.school) == (kind, name)


def schools(players, month: str, now: bool = True) -> dict[str, list[School]]:
    """Of each kind, the best first. In a month that is over only those that won something."""
    won, members = defaultdict(list), defaultdict(int)
    for player in players:
        profile = player.profile
        for school, points in profile.schools.get(month, {}).items():
            won[school].append((-points, player.name))
        if profile.school_kind:
            members[f"{profile.school_kind} {profile.school}"] += 1
    ranking = {kind: [] for kind in SCHOOLS}
    for school in {*won, *(members if now else ())}:
        kind, _, name = school.partition(" ")
        ranking[kind].append(School(
            kind, name, -sum(points for points, _ in won[school]) / SHARE, members[school],
            [player for _, player in sorted(won[school])[:MVPS]]))
    for each in ranking.values():
        each.sort(key=lambda school: (-school.points, -school.members, school.name))
    return ranking


def school_rank(players, month: str, player) -> int:
    """The player's in its school, 0 if it has won nothing for it in that month."""
    kind, name = player.profile.school_kind, player.profile.school
    won = {one.key: points for one, points in students(players, month, kind, name)}
    own = won.get(player.key, 0)
    return own and 1 + sum(points > own for points in won.values())


def daily(players, day: str) -> list[tuple]:
    """(player, 내공 won that day), the best first."""
    won = [(player, player.profile.days[day].gained) for player in players
           if player.name and day in player.profile.days and player.profile.days[day].gained]
    return sorted(won, key=lambda one: (-one[1], one[0].name))


def figures(players, what: str, group: int) -> list[tuple]:
    """(player, its speed, attack_speed or wins), the best first, among the grades of a group."""
    lowest, highest = GROUPS[group], [*GROUPS[1:], 1000][group]
    those = [(player, getattr(player.profile.record, what)) for player in players
             if player.name and lowest <= player.profile.record.grade < highest]
    return sorted(((player, value) for player, value in those if value),
                  key=lambda one: (-one[1], one[0].name))
