"""naegong FILE...         the ranking, from files of gibo records"""
import sys
from pathlib import Path

import gibo

import naegong


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    book = naegong.Book()
    try:
        texts = [text for path in sys.argv[1:]
                 for text in gibo.split(Path(path).read_text("utf-8"))]
        for record in naegong.counting(map(gibo.read, texts)):
            book.count(record)
    except (OSError, ValueError) as wrong:
        sys.exit(f"naegong: {wrong}")
    everyone = sorted(book.players.values(), key=lambda it: -it.profile.record.rating)
    for place, player in enumerate(everyone, 1):
        own = player.profile.record
        print(f"{place:4} {player.name or player.key[:8]} {naegong.GRADES[own.grade][0]} "
              f"{own.rating} {own.wins}:{own.losses} TP {player.profile.points}")


if __name__ == "__main__":
    main()
