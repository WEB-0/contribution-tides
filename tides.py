"""Draw a profile card from a rolling 52 weeks of public GitHub activity."""
import argparse
import csv
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html import escape
from io import StringIO
import json
from math import log1p
from pathlib import Path
import re
import shutil
import subprocess
from string import Template
import tempfile

from woodcut import ART, data_uri, motion_fields

WEEKS = 52
DAY = timedelta(days=1)
HERE = Path(__file__).resolve().parent


def pages(endpoint, *, allow_empty_repo=False, **fields):
    page = 1
    while True:
        command = ["gh", "api", "--method", "GET", endpoint,
                   "-f", "per_page=100", "-f", f"page={page}"]
        for key, value in fields.items():
            command.extend(["-f", f"{key}={value}"])
        response = subprocess.run(command, capture_output=True, text=True)
        if response.returncode:
            if allow_empty_repo and "Git Repository is empty" in response.stderr:
                return
            raise RuntimeError(f"Could not read {endpoint}: {response.stderr.strip()}")
        items = json.loads(response.stdout)
        yield from items
        if len(items) < 100:
            return
        page += 1


def by_owner(user, owner):
    # GitHub can return an unattributed commit or a PR without a user.
    login = (user or {}).get("login")
    return bool(login) and login.casefold() == owner.casefold()


def collect(owner, start, end, *, exclude=(), only=()):
    selected = {f"{owner}/{name}".casefold() for name in only}
    missing = selected.copy()
    skipped = {f"{owner}/{name}".casefold() for name in exclude}
    commits, pulls, languages = {}, {}, Counter()
    seen = set()
    for repo in pages(f"users/{owner}/repos", type="owner"):
        full_name = repo["full_name"].casefold()
        if repo["visibility"] != "public" or full_name in skipped or (selected and full_name not in selected):
            continue
        missing.discard(full_name)
        # A repository can cross a page boundary while we read the list.
        # A rename changes full_name but keeps the repository ID.
        key = repo.get("id", repo["full_name"].casefold())
        if key in seen:
            continue
        seen.add(key)
        base = f"repos/{repo['full_name']}"
        if not repo["fork"]:
            raw = subprocess.check_output(["gh", "api", f"{base}/languages"], text=True)
            languages.update(json.loads(raw))
        for item in pages(f"{base}/commits", allow_empty_repo=True,
                          sha=repo["default_branch"], author=owner,
                          since=f"{start}T00:00:00Z", until=f"{end}T23:59:59Z"):
            if by_owner(item.get("author"), owner):
                commits[item["sha"]] = item["commit"]["committer"]["date"]
        for item in pages(f"{base}/pulls", state="all", sort="created", direction="desc"):
            if item["created_at"][:10] < start.isoformat():
                break
            if by_owner(item.get("user"), owner):
                pulls[item["id"]] = item["created_at"]
    if missing:
        raise ValueError("No public owned repository found for " + ", ".join(sorted(missing)))
    return count_days(commits.values(), start, end), count_days(pulls.values(), start, end), languages


def count_days(timestamps, start, end):
    counts = Counter()
    for timestamp in timestamps:
        day = datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone(timezone.utc).date()
        if start <= day <= end:
            counts[day] += 1
    return counts


def weekly_chart(start, counts):
    baseline, step = 603, 1023 / WEEKS
    peak = max(counts)
    marks = []
    for index, count in enumerate(counts):
        x = 29 + step * index
        middle = x + step / 2
        first = start + index * 7 * DAY
        label = f"{first} ~ {first + 6 * DAY} · {count}건"
        if count:
            height = 34 * log1p(count) / log1p(peak)
            path = (f"M{x:.2f} {baseline} Q{x + step * .23:.2f} {baseline} {middle:.2f} {baseline-height:.2f} "
                    f"Q{x + step * .67:.2f} {baseline} {x+step:.2f} {baseline} Z")
            mark = f'<path d="{path}" fill="#ffd5a1"/>'
        else:
            mark = f'<circle cx="{middle:.2f}" cy="{baseline}" r="1.7" fill="#86b5b9"/>'
        marks.append(f"<g><title>{label}</title>{mark}</g>")
    return "\n".join(marks)


def language_legend(languages):
    total = sum(languages.values())
    if not total:
        return '<text x="794" y="408" font-size="16">집계된 언어 없음</text>', "집계된 언어 없음"

    ranked = sorted(languages.items(), key=lambda pair: (-pair[1], pair[0]))
    entries = ranked[:4]
    if len(ranked) > 4:
        entries.append(("기타", sum(size for _, size in ranked[4:])))
    inks = ["#233e5d", "#a84b37", "#457579", "#a17a3b", "#797865"]
    tags, summary = [], []
    left = 794.0
    for index, (name, size) in enumerate(entries):
        fraction = size / total
        width = 258 * fraction
        pct = f"{100 * fraction:.1f}%" if fraction >= .001 else "&lt;0.1%"
        shown_name = escape(name)
        color = inks[index]
        y = 410 + 24 * index
        fit = 'textLength="178" lengthAdjust="spacingAndGlyphs"' if len(name) > 19 else ""
        tags.extend([
            f'<rect x="{left:.3f}" y="378" width="{width:.3f}" height="7" fill="{color}"/>',
            f'<circle cx="799" cy="{y-5}" r="4.5" fill="{color}"/>',
            f'<text x="814" y="{y}" font-size="17" {fit}>{shown_name}</text>',
            f'<text x="1052" y="{y}" font-size="16" class="mono" text-anchor="end">{pct}</text>',
        ])
        summary.append(f"{shown_name} {pct}")
        left += width
    return "\n".join(tags), ", ".join(summary)


def weekly_totals(start, commits, pulls):
    """Return the same seven-day buckets for the chart and the CSV."""
    for index in range(WEEKS):
        first = start + index * 7 * DAY
        days = [first + offset * DAY for offset in range(7)]
        changes = sum(commits.get(day, 0) for day in days)
        requests = sum(pulls.get(day, 0) for day in days)
        yield first, days[-1], changes, requests, changes + requests


def weekly_csv(start, commits, pulls):
    stream = StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["start_utc", "end_utc", "commits", "pull_requests", "total"])
    writer.writerows(weekly_totals(start, commits, pulls))
    return stream.getvalue()


def daily_csv(start, commits, pulls):
    """Include quiet days so dates remain aligned across different reports."""
    stream = StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(["date_utc", "commits", "pull_requests", "total"])
    for offset in range(WEEKS * 7):
        day = start + offset * DAY
        changes, requests = commits.get(day, 0), pulls.get(day, 0)
        writer.writerow([day, changes, requests, changes + requests])
    return stream.getvalue()


def render(owner, end, commits, pulls, languages, *, still=False):
    start = end - (7 * WEEKS - 1) * DAY
    weeks = [total for *_, total in weekly_totals(start, commits, pulls)]
    legend, summary = language_legend(languages)
    template = Template((HERE / "ocean.svg.tmpl").read_text(encoding="utf-8"))
    wave_filter = wave_layer = motion_note = ""
    if not still:
        fields = motion_fields(weeks[-1])
        wave_filter = Template((HERE / "waves.svg.tmpl").read_text(encoding="utf-8")).substitute(fields)
        wave_layer = ('    <g class="moving" filter="url(#rolling-water)"><use xlink:href="#print"/>'
                      + fields["spray"] + "</g>\n")
        motion_note = " 원작에 움직임을 더했습니다."
    return template.substitute(owner=escape(owner), end=end, start=start,
                               commits=f"{sum(commits.values()):,}", prs=f"{sum(pulls.values()):,}",
                               recent=f"{weeks[-1]:,}", languages=legend, language_summary=summary,
                               owner_fit='textLength="156" lengthAdjust="spacingAndGlyphs"' if len(owner) > 11 else "",
                               print_image=data_uri("image/jpeg", ART.read_bytes()), motion_note=motion_note,
                               wave_filter=wave_filter, wave_layer=wave_layer,
                               week_chart=weekly_chart(start, weeks))


def save_output(target, text):
    """Replace a completed file on the same filesystem without making it owner-only."""
    with tempfile.TemporaryDirectory(dir=target.parent) as staging:
        pending = Path(staging) / "output"
        pending.write_text(text, encoding="utf-8")
        if target.is_file() and not target.is_symlink():
            pending.chmod(target.stat().st_mode & 0o777)
        pending.replace(target)


def save_report(svg_path, svg, csv_path, table):
    """Restore the previous card if the companion CSV cannot be published."""
    with tempfile.TemporaryDirectory(dir=svg_path.parent) as staging:
        backup = Path(staging) / "previous"
        existed = svg_path.is_symlink() or svg_path.is_file()
        if existed:
            shutil.copy2(svg_path, backup, follow_symlinks=False)
        save_output(svg_path, svg)
        try:
            save_output(csv_path, table)
        except OSError:
            if existed:
                backup.replace(svg_path)
            else:
                svg_path.unlink()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("owner", help="GitHub username")
    parser.add_argument("--output", type=Path, default=HERE / "tides.svg")
    table = parser.add_mutually_exclusive_group()
    table.add_argument("--weekly-csv", type=Path, metavar="PATH",
                       help="also write 52 weekly commit and PR totals as CSV")
    table.add_argument("--daily-csv", type=Path, metavar="PATH",
                       help="also write 364 daily commit and PR totals as CSV")
    parser.add_argument("--through", metavar="YYYY-MM-DD",
                        help="end the 52 weeks on this UTC date (default: today)")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--exclude-repo", dest="exclude", action="append", default=[], metavar="NAME",
                       help="omit this owned repository from every metric (repeatable, no owner prefix)")
    scope.add_argument("--only-repo", dest="only", action="append", default=[], metavar="NAME",
                       help="include only the specified public repositories (repeatable, no owner prefix)")
    parser.add_argument("--still", action="store_true", help="omit motion layers and animation filters")
    args = parser.parse_args()
    for name in args.exclude or args.only:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name in {".", ".."}:
            parser.error("Use the repository name without the owner for --exclude-repo or --only-repo.")
    csv_path = args.weekly_csv or args.daily_csv
    if csv_path and csv_path.resolve() == args.output.resolve():
        parser.error("Choose different paths for the SVG and CSV.")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,38}", args.owner):
        parser.error("Expected a GitHub username.")
    today = datetime.now(timezone.utc).date()
    end = today
    if args.through is not None:
        try:
            end = date.fromisoformat(args.through)
        except ValueError:
            parser.error("Use YYYY-MM-DD for --through.")
        if end.isoformat() != args.through or end > today or end < date.min + (7 * WEEKS - 1) * DAY:
            parser.error("Choose a YYYY-MM-DD through today with room for 52 weeks.")
    start = end - (7 * WEEKS - 1) * DAY
    scope_args = {"only": args.only} if args.only else {"exclude": args.exclude}
    try:
        commits, pulls, languages = collect(args.owner, start, end, **scope_args)
    except ValueError as error:
        parser.error(str(error))
    svg = render(args.owner, end, commits, pulls, languages, still=args.still)
    if csv_path:
        export = daily_csv if args.daily_csv else weekly_csv
        save_report(args.output, svg, csv_path, export(start, commits, pulls))
    else:
        save_output(args.output, svg)


if __name__ == "__main__":
    main()
