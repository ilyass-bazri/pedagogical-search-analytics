#!/usr/bin/env python3
"""Hadoop Streaming reducer.

stdin : mapper lines sorted by (thème_id, semaine)
stdout: thème_id \t semaine \t nb_recherches \t nb_sans_resultat

Hadoop must sort/partition on the first 2 fields: -D stream.num.map.output.key.fields=2
"""
import sys


def reduce_lines(lines):
    """Sum consecutive lines with the same (thème_id, semaine). Yields output lines."""
    key, searches, zero = None, 0, 0
    for line in lines:
        theme, week, count, z = line.rstrip("\n").split("\t")
        if (theme, week) != key:
            if key is not None:
                yield f"{key[0]}\t{key[1]}\t{searches}\t{zero}"
            key, searches, zero = (theme, week), 0, 0
        searches += int(count)
        zero += int(z)
    if key is not None:
        yield f"{key[0]}\t{key[1]}\t{searches}\t{zero}"


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for out in reduce_lines(sys.stdin):
        print(out)


if __name__ == "__main__":
    main()
