"""Draw a profile card from a rolling 52 weeks of public GitHub activity."""
import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from html import escape
import json
from math import exp, log1p
from pathlib import Path
import re
import subprocess
from string import Template
import tempfile

WEEKS = 52
DAY = timedelta(days=1)
HERE = Path(__file__).resolve().parent


def api(endpoint, **fields):
    command = ["gh", "api", "--method", "GET", endpoint]
    for key, value in fields.items():
        command.extend(["-f", f"{key}={value}"])
    return json.loads(subprocess.check_output(command, text=True))


def search(endpoint, query, qualifier, start, end):
    """Partition large windows before hitting GitHub Search's 1,000-result limit."""
    fields = {"q": f"{query} {qualifier}:{start}..{end}", "per_page": 100}
    page = api(endpoint, **fields)
    if page["incomplete_results"]:
        raise RuntimeError("GitHub returned incomplete results. Retry this run.")
    if page["total_count"] > 1000:
        if start == end:
            raise RuntimeError(f"GitHub Search limit exceeded on {start}.")
        middle = start + timedelta(days=(end - start).days // 2)
        yield from search(endpoint, query, qualifier, start, middle)
        yield from search(endpoint, query, qualifier, middle + DAY, end)
        return
    yield from page["items"]
    for index in range(2, (page["total_count"] + 99) // 100 + 1):
        more = api(endpoint, **fields, page=index)
        if more["incomplete_results"]:
            raise RuntimeError("GitHub returned incomplete results. Retry this run.")
        yield from more["items"]


@lru_cache(maxsize=None)
def public_repo(name):
    return api(f"repos/{name}")["visibility"] == "public"


def collect(owner, start, end):
    query = f"author:{owner} is:public"
    commits, pulls = {}, {}
    for item in search("search/commits", query, "author-date", start, end):
        if not item["repository"]["private"]:
            commits[item["sha"]] = item["commit"]["author"]["date"]
    for item in search("search/issues", query + " is:pr", "created", start, end):
        name = item["repository_url"].removeprefix("https://api.github.com/repos/")
        if public_repo(name):
            pulls[item["id"]] = item["created_at"]
    return [count_days(entries.values(), start, end) for entries in (commits, pulls)]


def count_days(timestamps, start, end):
    counts = Counter()
    for timestamp in timestamps:
        day = datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone(timezone.utc).date()
        if start <= day <= end:
            counts[day] += 1
    return counts


def weekly_chart(start, counts):
    baseline, step = 379, 924 / WEEKS
    peak = max(counts)
    marks = []
    for index, count in enumerate(counts):
        x = 38 + step * index
        middle = x + step / 2
        first = start + index * 7 * DAY
        label = f"{first} ~ {first + 6 * DAY} · {count}건"
        if count:
            height = 41 * log1p(count) / log1p(peak)
            path = (f"M{x:.2f} {baseline} Q{x + step * .23:.2f} {baseline} {middle:.2f} {baseline-height:.2f} "
                    f"Q{x + step * .67:.2f} {baseline} {x+step:.2f} {baseline} Z")
            mark = f'<path d="{path}" fill="#ffd5a1"/>'
        else:
            mark = f'<circle cx="{middle:.2f}" cy="{baseline}" r="1.7" fill="#86b5b9"/>'
        marks.append(f"<g><title>{label}</title>{mark}</g>")
    return "\n".join(marks)


def render(owner, end, commits, pulls):
    start = end - (7 * WEEKS - 1) * DAY
    days = commits + pulls
    weeks = [sum(days[start + (w * 7 + d) * DAY] for d in range(7)) for w in range(WEEKS)]
    scale = .49 + .51 * (1 - exp(-weeks[-1] / 14))
    template = Template((HERE / "ocean.svg.tmpl").read_text(encoding="utf-8"))
    return template.substitute(owner=escape(owner), end=end, start=start,
                               commits=f"{sum(commits.values()):,}", prs=f"{sum(pulls.values()):,}",
                               recent=f"{weeks[-1]:,}", wave_scale=f"{scale:.4f}",
                               week_chart=weekly_chart(start, weeks))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("owner", help="GitHub username")
    parser.add_argument("--output", type=Path, default=HERE / "tides.svg")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,38}", args.owner):
        parser.error("Expected a GitHub username.")
    end = datetime.now(timezone.utc).date()
    commits, pulls = collect(args.owner, end - (7 * WEEKS - 1) * DAY, end)
    svg = render(args.owner, end, commits, pulls)
    with tempfile.NamedTemporaryFile(mode="w", dir=args.output.parent, delete=False, encoding="utf-8") as temp:
        temp.write(svg)
    Path(temp.name).replace(args.output)


if __name__ == "__main__":
    main()
