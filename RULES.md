# Rules

What the server decides, whatever client the players have. The code is in
[`naegong/`](naegong), the numbers are in [`settings.py`](naegong/settings.py); rooms and the lobby
are [gate](https://github.com/pie27182/tet-gate)'s.

Every rule says where it comes from:

- **client**: its code, texts or pictures tell it;
- **video**: recordings of the original show it;
- **site**: the original's own web site of 2010 or 2012 tells it, as Common Crawl kept it;
- **ours**: nothing found tells how the original did it.

## Players

- An account has a name, a password and a gender. Its player has a nickname, which is what others
  see: 4 to 12 bytes of letters, digits and Hangul, a syllable being two. *client*
- A player is in one place only: a second login is refused. *client*: a text of its (10110)
- A new player has 1,000 TP (*ours*: the [Season 2 launch gift](https://navercorp.com/media/pressReleasesDetail?seq=27804)
  made a starting balance) and 0 내공 (*video*).
- A guild is its name: whoever enters the same one is in it, too. *ours*: how a guild was founded and
  joined, only Hangame's web site told.
- A profile shows a school's name and the player's rank in it, or "No school" and "--" (0x0047C1D0);
  the client has no message to set either. *client*. The web site did: see Schools.
- What counts by the day begins anew at six in the morning in Seoul, for those who are
  online too. *client*: a text of its (5260) lets games won for the day last until 06:00

## Rooms

- A channel has 100 rooms of up to six seats. The lobby shows all of them, and a click on the button
  of a free place makes a room there. A channel takes 2,000
  players. *client*
- Two who press the button of the same free place get one room: the slower one joins it. *ours* Who
  wants a password or a friends' room gets another.
- A friends' room is open to the friends of its host and to the invited. *ours*: the original had
  links for it, which its web site made.
- A player may create 12 rooms a day on this server (*ours*, up from 7), and any number with
  T10003, T10006 or T10014. The client reads the allowance from `Channel_OrderTypeDayCntInfoTetrisToC`
  and uses it to show the counter (0x00491A43) and allow creation (0x00491830). *client*
- Only the host starts a game, even one who watches it. *client*: the others may vote to send away a
  host who does not start (10166)
- Who created the room is its host. When the host leaves, the next seat is (*ours*), and the room is
  a normal, a plus or a super one by the items of the new host. *client*
- A host whose item for the room runs out during a game leaves the room after it. *client*
- Who was sent away by the host cannot come back into the room. *client*

## Games

| Mode | Who wins |
|---|---|
| items (아이템전), no items (노템전), survival (서바이벌) | the last one in |
| race (레이스) | who first clears the blocks that are the goal |
| painting (페인팅) | who has most of the picture when somebody finished it or the time is up |

It takes two sides: a team, or a player without one. *client* A game that is over within 3 seconds
does not count: that is when the host's client asks. *client* Nor does one between teams that all
together cleared no more lines than there are players, except a race in which somebody cleared a block. *client*

**Places.** The client judges for itself while the game lasts, and the server's result has to agree
with it. *client*

- Whoever went out later is ahead.
- When somebody finished a race, those still playing are ahead of those who were out, by blocks
  cleared. If nobody did, it goes by who was out.
- A painting goes by whole percents, then by whole seconds, then by pieces skipped.
- A team has the place of its best member; in a finished race its members' blocks are added up.
- Equal results share a place, and the next one follows without a gap: 1, 2, 2, 3.

First place is a win, for a whole team too, and any other a loss. *client*: it plays the
music of a win for the first place alone (0x005796C0). The figures of a game (lines,
speed, combo …) are those that the player's client reports.

**The pieces** are each client's own affair; the server only shows them to the others. *client*

- A player's pieces come from a bag with one of each of the seven, filled anew when it is empty.
- On level n a piece falls a row in (0.8 − 0.007 (n − 1))^(n − 1) seconds, the formula of the official
  Tetris rules: 1 on level 1, 0.36 on level 5, 0.06 on level 10, 0.007 on level 15, the last.
- The level goes up for everyone, with every ten lines of whoever has most among those still playing.
- A piece locks half a second after it came to rest. Up to 15 moves start that time anew. The next one
  comes 0.2 seconds later.

## 내공 and grades

내공 is a number from 0 up, and stands for one of 26 grades. *client*, *site*: the best had 1,308,461
in 2012

| | from | | from | | from |
|---|---|---|---|---|---|
| 초보 | 0 | 고수(중) | 22,000 | 초인(중) | 57,600 |
| 평민(하) | 1,000 | 고수(상) | 26,000 | 초인(상) | 63,500 |
| 평민(중) | 3,500 | 영웅(하) | 30,000 | 패왕 | 70,000 |
| 평민(상) | 6,000 | 영웅(중) | 32,000 | 제왕 | 71,000 |
| 중수(하) | 8,700 | 영웅(상) | 35,400 | 마왕 | 72,000 |
| 중수(중) | 11,600 | 지존(하) | 39,000 | 초급신 | 73,000 |
| 중수(상) | 14,800 | 지존(중) | 42,800 | 중급신 | 74,000 |
| 고수(하) | 18,300 | 지존(상) | 47,200 | 상급신 | 76,000 |
| | | 초인(하) | 52,200 | 절대신 | 80,000 |

What a game brings depends on the grade. *client*, *site*: there the graded arenas had this rule, and
the free one took from everybody who lost. The one arena here stands for all of them.

- **초보 to 고수** win in every place. 5, and 5 more for each player behind: the first of six
  has the 30 that a [guide of 2010](https://harddrop.com/forums/index.php?topic=2737) tells.
- **영웅 to 초인** win from those behind; only the last place loses.
- **패왕 and above** win from those behind and lose to those ahead.

What passes between a player and a side ahead or behind (a team, or another player), with N players
in the game and the sum going over that side's players: *video*

```
max(1, round(sum(55.6 + (the loser's 내공 - the winner's) / 912) / (N - 1)))
```

That is 11 for each pair of six equal players, and 33 between two equal teams of three. It gives all
30 results that two recordings show
([1](https://www.youtube.com/watch?v=oXihc5tuE4M), [2](https://www.youtube.com/watch?v=v_4iwqAFT1M)).

- The host wins 20% more with the item T10003, 50% more with T10006. *client*
- T10021 and T10022 double what a game brings, the host's part too. *client*
- Leaving a game counts as a loss, wins nothing and costs 50 more. *client*, the number *ours*

## TP

- The first place brings 6 TP, and each one after it 1 less. Six for a win is in the same guide and in a
  [recording](https://www.youtube.com/watch?v=oXihc5tuE4M). The places after it go by a
  [review](http://www.onlifezone.com/game_review/5368624), which has 4 to 5 for a game of four players.
- The host has 1 more with T10003 or T10006. *client*, the number *ours*
- The emblem T20039, when shown, brings 5% more. *client*
- After 2,000 TP in a day a game brings 1. *client*
- A grade reached for the first time brings 50. *client*, the number *ours*: the window has
  room for two digits

**Time Service TP.** The original's `Images/timeservice/PopupTimeServiceBG3.png` and `PieBoard.png`
show extra 100, 200 and 500 TP at 30, 40 and 60 matches during its evening service. From 2027-01-16
06:00 Seoul these are daily totals earned at any hour (*ours*): add 100, 100 and 300 TP to the
match at each mark. The bonus shares the 2,000 TP daily allowance and event multipliers apply only
to the usual match TP. A counted multiplayer match qualifies for each finisher who cleared a line,
cleared a Race goal block or completed at least 1% in Painting. The day is the day the match began,
reset at 06:00 Seoul. Earlier matches give exactly what they gave before.

**Daily streak** (*ours*). From the same date, the first qualifying match on consecutive days adds
10, 15, 20, 25, 30, 40 and 60 TP. After day seven, or after a day without a qualifying match, the
next qualifying day starts at 10 TP. This is 200 TP in a full cycle and shares the daily allowance.
The calendar's monthly item gifts are counted separately.

At 4 ordinary TP per match, 30, 40 or 60 qualifying matches in a day bring 220, 360 or 740 TP before
the streak. The 19,800 TP Super Pack takes 76, 49 or 25 consecutive playing days at those paces,
starting with 1,000 TP and saving all earnings. The 2,000 TP in the pack comes after buying it.

## Records

- Wins, losses, the best win streak, the best combo, the best grade.
- Two averages, of lines a minute (평속) over the last 100 games and of lines sent a minute (공속) over
  the last 10. Only games without items in which the player cleared five lines count. *client*
- **Single Mode** keeps the five best results of each mode with their days: Marathon and Ultra by
  score, 40 lines by time, if they were cleared. A player's rank goes by the best result among
  everyone's.

## Missions

A mission opens an emblem and a title in the shop. The client's pictures tell the goals of these four:

| Goal | Opens |
|---|---|
| a combo of 10 | T20017, T30004 |
| a combo of 13 | T20016, T30003 |
| 1,000 wins | T20020, T30008 |
| 10,000 wins | T20019, T30007 |

## The shop

Products, prices and what is in them are in [`goods.txt`](naegong/goods.txt), by the
client's own catalogue; the original's second currency is TP here. An item lasts for a time, has a
number of uses, or lasts for ever. One more of it adds to the time or the uses. *client*

| Item | |
|---|---|
| T10003, T10006 | the host's room is a plus or a super room: any number a day, more 내공 and TP; for all in it the client allows more holds |
| T10014 | any number of rooms a day |
| T10004, T10005 | hold as often as one likes; see all six next pieces instead of two |
| T10008 | rooms with a password (so do T10003 and T10006) |
| T10016, T10019 | at once: a new record; 내공 back to 0. The best grade stays |
| T10017, T10018 | at once: 1,000 or 2,000 내공, for grades up to 마왕 |
| T10020 | one change of the nickname |
| T10021, T10022 | twice the 내공 for some hours or days, for grades below 초인; it waits until the player starts it |
| T10015 | a hammer: opens one Happy Cube |
| T90002, T90003 | four more slots for emblems or titles; everyone has 4, and 40 are the most |
| T20…, T30… | emblems (엠블럼) and titles (호칭), some for men or for women only; T20000, the medal of the grade, is everyone's |

**Clubs** (자유Club, 로열Club) give the effects of their items, and some TP, for 30 days, and are paid
again every 30 days until the player leaves. Joining one ends the club before it and the items that it
has too; what these were worth is taken off the price, down to 100 TP. The worth is the price
of 30 days for the days not used. *client* Too little TP for the next 30 days ends the club.

**Gifts.** What the original sold for real money, but for the clubs, may be given to another player. It
waits in the receiver's gift box for up to a year. *client*

**Happy Cubes** (해피큐브). A player may win one in a game. A hammer opens it, and the prize goes to the
gift box. The prizes are the client's; the dearer, the rarer is *ours*.

## Events

There are none until an operator makes one: the games that begin in its time bring so many times the TP,
or the 내공 that is won. The original had such evenings, from 8 to 11: 타임이벤트 doubled either, 타임서비스
gave up to four times the 내공. *client*: its pictures

An event is a deed made before it begins, so what has been played stays as it was. Of two at the same
time the larger one counts. The emblems and titles of the original's events, for 0 TP in the client's
catalogue, are not in the shop: an operator can give them.

## Schools, attendance and rankings

None of this is in the client but the school in the profile. It adds to the rules of the game and changes none.

- A player enters one school, of four kinds, and can change it after 30 days. *site*
- A school gets 1% of the 내공 that its players win while they are in it; what they lose takes nothing
  from it. All begin at 0 each month, and the three best of each kind go into the hall of fame. *site*
- The three who won most for a school are its MVPs. *site*
- One game makes a day of attendance, and ten games a T-stamp. *site* The gifts after 10, 20 and
  28 days are the client's title and emblems for attendance; the numbers of days are *ours*.
- 일일랭킹 is the 내공 won since 06:00. 이색랭킹 has speed, attack and wins for three groups of
  grades. *site* Where the groups begin is *ours*. So is that a month begins at 06:00, too.

## Not known

What the original did and nothing found so far tells: the 내공 for the places after the first below
영웅; the host's TP and those for a new grade; the
bonus for speed; the goals of the missions for T20014, T20015, T20018, T20021 and T20022 (they are
sold without one); the odds of a Happy Cube's prizes. Recordings of
[2013](https://www.youtube.com/watch?v=kCukE5DYaWM) show far larger gains of 내공 than the formula
gives, by a rule that cannot be read from them.
