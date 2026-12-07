"""Check that the accounts, games and collection files in each folder follow
the fixed-width formats in the project requirements.

    python3 scripts/check_files.py runs/final/day1 runs/final/day2 ...

accounts.txt   USERNAME(15) TT CCCCCCCCC   28 chars, TT in AA/AM/FS/BS/SS, credit 999999.99 max
games.txt      NAME(26) SELLER(15) PPPPPP  49 chars, price 999.99 max, unique names
collection.txt NAME(26) OWNER(15)          42 chars
Every file ends with an END line padded to the same width. Exits 1 on any problem.
"""
import re
import sys
from pathlib import Path

TYPES = {"AA", "AM", "FS", "BS", "SS"}
CREDIT = re.compile(r"^\d{6}\.\d{2}$")
PRICE = re.compile(r"^\d{3}\.\d{2}$")


def check(path, width, check_line):
    problems = []
    lines = path.read_text().split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if not lines or lines[-1] != "END".ljust(width):
        problems.append(f"{path}: last line is not END padded to {width}")
    seen = set()
    for number, line in enumerate(lines[:-1], 1):
        if len(line) != width:
            problems.append(f"{path}:{number}: {len(line)} chars, expected {width}")
            continue
        problems += [f"{path}:{number}: {p}" for p in check_line(line, seen)]
    return problems


def account_line(line, seen):
    name, sep1, kind, sep2, credit = line[:15], line[15], line[16:18], line[18], line[19:]
    out = []
    if not name.strip() or sep1 != " " or sep2 != " ":
        out.append("bad username/spacing")
    if kind not in TYPES:
        out.append(f"bad user type {kind!r}")
    if not CREDIT.match(credit):
        out.append(f"bad credit {credit!r}")
    if name in seen:
        out.append(f"duplicate user {name.strip()}")
    seen.add(name)
    return out


def game_line(line, seen):
    name, seller, price = line[:26], line[27:42], line[43:]
    out = []
    if not name.strip() or not seller.strip() or line[26] != " " or line[42] != " ":
        out.append("bad name/seller/spacing")
    if not PRICE.match(price):
        out.append(f"bad price {price!r}")
    if name in seen:
        out.append(f"duplicate game {name.strip()}")
    seen.add(name)
    return out


def collection_line(line, seen):
    name, owner = line[:26], line[27:]
    out = []
    if not name.strip() or not owner.strip() or line[26] != " ":
        out.append("bad name/owner/spacing")
    if (name, owner) in seen:
        out.append(f"duplicate row {name.strip()}/{owner.strip()}")
    seen.add((name, owner))
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    failed = False
    for folder in map(Path, sys.argv[1:]):
        problems = (check(folder / "accounts.txt", 28, account_line)
                    + check(folder / "games.txt", 49, game_line)
                    + check(folder / "collection.txt", 42, collection_line))
        print(f"{folder}: {'OK' if not problems else f'{len(problems)} problem(s)'}")
        for p in problems:
            print("  PROBLEM:", p)
        failed = failed or bool(problems)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
