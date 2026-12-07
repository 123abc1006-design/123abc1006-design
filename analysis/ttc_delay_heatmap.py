"""Plot 2025 TTC subway records with positive delay. Requires matplotlib."""

import argparse
import json
from datetime import date, time
from pathlib import Path
from urllib.request import urlopen

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap


DATA_URL = (
    "https://ckan0.cf.opendata.inter.prod-toronto.ca/dataset/"
    "996cfe8d-fb35-40ce-b569-698d51fc683b/resource/"
    "fed58a09-14bc-403f-9166-00397c7822a7/download/ttc-subway-delay-data-since-2025.json"
)
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "ttc-delay-heatmap.png"
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
YEAR = 2025


def summarize(records):
    counts = [[0] * 24 for _ in WEEKDAYS]
    skipped = 0
    for row in records:
        try:
            day = date.fromisoformat(row["Date"])
            if day.year != YEAR or float(row["Min Delay"]) <= 0:
                continue
            hour = time.fromisoformat(row["Time"]).hour
        except (KeyError, TypeError, ValueError):
            skipped += 1
            continue
        counts[day.weekday()][hour] += 1
    return counts, skipped


def render(counts, target):
    maximum = max(map(max, counts))
    palette = LinearSegmentedColormap.from_list(
        "ttc-blue", ["#edf2fc", "#a3b3ec", "#526ac0", "#292355"]
    )
    fig, axis = plt.subplots(figsize=(8.8, 3.5), dpi=160, facecolor="#f6f8ff")
    fig.subplots_adjust(left=0.095, right=0.92, top=0.75, bottom=0.23)
    image = axis.pcolormesh(
        counts, cmap=palette, vmin=0, vmax=maximum,
        edgecolors="#f6f8ff", linewidth=0.8,
    )
    axis.invert_yaxis()
    axis.set_yticks([i + 0.5 for i in range(7)], labels=WEEKDAYS)
    axis.set_xticks([i + 0.5 for i in range(0, 24, 3)],
                    labels=[f"{i:02}:00" for i in range(0, 24, 3)])
    axis.tick_params(length=0, labelsize=9, colors="#3e5271", pad=6)
    axis.set_xlabel("Local time of incident", fontsize=9, color="#3e5271", labelpad=8)
    for spine in axis.spines.values():
        spine.set_visible(False)

    legend = fig.colorbar(image, ax=axis, pad=0.035, fraction=0.03)
    legend.outline.set_visible(False)
    legend.ax.tick_params(length=0, labelsize=8, colors="#3e5271")
    legend.set_label("Incident records", fontsize=8, color="#3e5271")
    fig.text(0.095, 0.89, "When did the TTC subway report delays?",
             fontsize=17, color="#172b4d", weight="bold")
    fig.text(0.095, 0.81, "2025 · Counts of records with positive delay, by weekday and hour",
             fontsize=9, color="#3e5271")
    fig.text(0.095, 0.08, "Source  City of Toronto Open Data · TTC Subway Delay Data",
             fontsize=8, color="#556583")
    fig.text(0.095, 0.038, "Contains information licensed under the Open Government Licence – Toronto.",
             fontsize=8, color="#556583")
    fig.savefig(target, facecolor=fig.get_facecolor())
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, help="Use a local copy of the official JSON.")
    args = parser.parse_args()
    if args.data:
        records = json.loads(args.data.read_text(encoding="utf-8-sig"))
    else:
        with urlopen(DATA_URL, timeout=30) as response:
            records = json.loads(response.read().decode("utf-8-sig"))

    counts, skipped = summarize(records)
    if not any(map(any, counts)):
        raise SystemExit(f"No qualifying records found for {YEAR}.")

    render(counts, OUTPUT)
    day, hour = max(((day, hour) for day in range(7) for hour in range(24)),
                    key=lambda cell: counts[cell[0]][cell[1]])
    print(f"{sum(map(sum, counts)):,} records plotted. {skipped} rows unreadable.")
    print(f"Peak: {WEEKDAYS[day]} {hour:02}:00, {counts[day][hour]:,} records.")


if __name__ == "__main__":
    main()
