# tet-naegong

내공: the rules of Hangame Tetris, as `Tet4.exe` 1.3.4 shows them. What a game brings, the 26 grades, TP,
the shop, clubs, missions and Happy Cubes: [RULES.md](RULES.md) has them all, and how we know them. They
are the rules of [tet4-server], and so is the code: `rating.py`, `goods.py`, `missions.py`, `profile.py`,
`match.py` and `goods.txt`.

What is new is that they can be counted from [gibo] records. Places that have the same records have
the same players, with the same 내공, TP and things, and no place is the main one.

    naegong FILE...         the ranking

```python
book = naegong.Book()
for record in naegong.counting(records):    # those that are sealed, in their order
    book.count(record)
print([(player.name, player.profile.points) for player in book.players.values()])
```

Python 3.10 or later, [tet-gibo][gibo], and nothing else:

    pip install git+https://github.com/pie27182/tet-naegong

`ranks.py` has the rankings of the original's web site: schools, the day's, and those of speed, attack and wins.

## Deeds

Nobody else can have a name that is taken: [bang] sees to that. What a player does between games is a record as well. It happens as a whole, or not at all.

| | |
|---|---|
| `enter F ACCOUNT` | a new player: `F` or `M`, and the name that it logs in with |
| `name NAME` | its nickname. The first is free, another one takes the item T10020 |
| `friend KEY`, `part KEY` | asks another player or agrees to being asked; does not want it any more |
| `buy GOOD N` | a GOOD is a code of `goods.txt` with its period: `PF0HT10005D003` |
| `give GOOD N KEY WORDS` | to another player |
| `take GIFT` | out of the gift box |
| `open` | a Happy Cube with a hammer. The hash of the sealed record draws the prize |
| `wear EMBLEM TITLE`, `drop ITEM` | "-": no title |
| `leave`, `stay` | whether the club is paid again after its thirty days |
| `room` | one of the day's rooms |
| `guild NAME`, `school RANK NAME` | the latter from an operator |
| `enrol KIND NAME` | into a school: `elementary`, `middle`, `high` or `university` |
| `attend N` | the gift for N days with a game in this month |
| `post`, `reply`, `like`, `hide`, `vote` and, from an operator, `poll`, `remove` | for the boards of the web site. They count for nothing here: gate's `board.py` reads them |
| `grant-tp N`, `grant-cubes N`, `grant-item GOOD` | from an operator |

Who seals records is believed, so a place counts only those of judges whom it trusts.

[tet4-server]: https://github.com/pie27182/tet4-server
[bang]: https://github.com/pie27182/tet-bang
[gibo]: https://github.com/pie27182/tet-gibo
