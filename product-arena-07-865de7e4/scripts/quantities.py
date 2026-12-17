"""Compare two independent transcriptions of labelled quantities.

Each non-empty line holds one stable label and one quantity:
    S041 & 1681
    Control mass = 1.20 mg
    Dose = -2.5e-3 mL
Fields compared: sign, value, exponent, unit. Labels anchor rows, so swapping
two values is reported even when the multiset of numbers is unchanged.
This checks transcribed text only; it does not extract a PDF or validate TeX.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

ROW = re.compile(
    r"(?P<label>[^&=]+?)\s*(?:&|=)\s*\$?"
    r"(?P<sign>[+−-]?)(?P<value>\d+(?:\.\d+)?|\.\d+)"
    r"(?:[eE](?P<exponent>[+-]?\d+))?\$?\s*"
    r"(?P<unit>[A-Za-zµμ%]+)?\s*(?:\\\\)?"
)


def _normalise(fields):
    """Fold typographic variants that do not change the recorded quantity."""
    normalised = dict(fields)
    if normalised.get("sign") == "−":
        normalised["sign"] = "-"
    for key in ("value", "exponent", "unit"):
        value = normalised.get(key)
        if isinstance(value, str):
            normalised[key] = unicodedata.normalize("NFKC", value)
    return normalised


def _check_math_delimiters(line, number):
    # Count unescaped dollar signs so a truncated math delimiter is not
    # silently compared as if it were a valid transcription.
    count = len(re.findall(r"(?<!\\)\$", line))
    if count % 2:
        raise ValueError("Unbalanced $ on line %d: %s" % (number, line))


def read(text):
    data = {}
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if not stripped:
            continue
        _check_math_delimiters(stripped, number)
        match = ROW.fullmatch(stripped)
        if not match:
            raise ValueError("Unsupported line %d: %s" % (number, line))
        fields = match.groupdict()
        label = fields.pop("label").strip()
        if not label:
            raise ValueError("Empty label on line %d" % number)
        if label in data:
            raise ValueError("Ambiguous label %s (lines %d and %d)" % (label, data[label][0], number))
        data[label] = (number, _normalise(fields))
    if not data:
        raise ValueError("Empty extraction")
    return data


def compare(source, draft):
    left, right = read(source), read(draft)
    for label in sorted(left.keys() | right.keys()):
        source_line, original = left.get(label, (None, {}))
        draft_line, current = right.get(label, (None, {}))
        if original != current:
            yield {
                "anchor": label,
                "source_line": source_line,
                "draft_line": draft_line,
                "original": original,
                "draft": current,
                "fields": sorted(field for field in original.keys() | current.keys()
                                 if original.get(field) != current.get(field)),
            }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="Original transcription, one labelled quantity per line")
    parser.add_argument("draft", help="Draft transcription with the same labels")
    args = parser.parse_args(argv)
    try:
        source = Path(args.source).read_text(encoding="utf-8")
        draft = Path(args.draft).read_text(encoding="utf-8")
        differences = list(compare(source, draft))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        print("quantities.py: " + str(error), file=sys.stderr)
        return 2
    print(json.dumps(differences, ensure_ascii=False, indent=2))
    return 1 if differences else 0


if __name__ == "__main__":
    sys.exit(main())
