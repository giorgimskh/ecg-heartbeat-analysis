"""Read one signal column from the common CSV layouts."""
import csv
import re
from itertools import chain, islice

import numpy as np

NUMBER = re.compile(r"[+-]?(\d+[.,]?\d*|[.,]\d+)(e[+-]?\d+)?", re.I)
HERTZ = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:hz|hert\S*)", re.I)
RATE_LABEL = re.compile(r"(?:sampl(?:e|ing)[ _-]?(?:rate|frequency)|fs)(?: ?\(hz\))?", re.I)


def cells(line, delimiter):
    return [cell.strip() for cell in next(csv.reader([line.strip()], delimiter=delimiter), [])]


def stated_rate(row):
    """Return the sample rate from a row such as Sample Rate,512 hertz.

    Exports translate the label, so a value with a unit is enough.
    """
    if len(row) < 2:
        return None
    match = HERTZ.fullmatch(row[1])
    if not match and RATE_LABEL.fullmatch(row[0]):
        match = re.fullmatch(r"(\d+(?:[.,]\d+)?)", row[1])
    return float(match[1].replace(",", ".")) if match else None


def layout(lines):
    """Return (delimiter, first line of the table, has header, sample rate).

    Exports can start with rows of recording details. Skip them only if they
    state a sample rate, or if a blank line and a header row follow. Otherwise
    a bad value near the top could be mistaken for a detail and dropped.
    """
    first = next((line for line in lines if line.strip()), "")
    plain = re.sub(r'"[^"]*"', "", first)
    delimiter = ";" if ";" in plain and "," not in plain else ","
    rows = [cells(line, delimiter) for line in lines]
    data = next((i for i, row in enumerate(rows) if row and all(map(NUMBER.fullmatch, row))), 0)
    above = rows[data - 1] if data else []
    header = len(above) == len(rows[data]) if data else True
    if header and any(map(NUMBER.fullmatch, above)):
        return delimiter, 0, True, None
    details = rows[:data - header] if data else []
    rate = next((rate for row in details if (rate := stated_rate(row))), None)
    described = sum(len(row) > 1 for row in details) >= 2 and [] in details and header
    if not rate and not described:
        return delimiter, 0, True, None
    return delimiter, data - header, header, rate


def read_recording(path, column):
    """Return the values of a column and the sample rate stated in the file, if any."""
    with path.open(encoding="utf-8-sig", newline="") as source:
        head = list(islice(source, 100))
        delimiter, start, header, rate = layout(head)
        reader = csv.reader(chain(head[start:], source), delimiter=delimiter, strict=True)
        rows = (row for row in reader if row)
        names = [name.strip() for name in next(rows, [])] if header else ["ecg"]
        if names.count(column) != 1:
            raise ValueError(f"expected exactly one column named {column!r}")
        index = names.index(column)
        # A comma can only be a decimal sign if it does not separate the columns.
        decimal_comma = delimiter == ";" or not header
        values, marks = [], set()
        for row in rows:
            line = start + reader.line_num
            if not header and len(row) > 1:
                raise ValueError(f"several values at line {line}. Add a header row with column names")
            try:
                text = row[index]
                if decimal_comma:
                    marks |= {mark for mark in ".," if mark in text}
                    text = text.replace(",", ".")
                value = float(text)
                if not np.isfinite(value) or len(marks) > 1:
                    raise ValueError
            except (IndexError, ValueError):
                raise ValueError(f"invalid {column!r} at line {line}") from None
            values.append(value)
        return values, rate
