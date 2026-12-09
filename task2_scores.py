import io

import matplotlib.pyplot as plt
import pandas as pd
import requests

URL = "https://raw.githubusercontent.com/Irja-Multazamy/datamining/main/StudentsPerformance.csv"
SUBJECTS = ["math score", "reading score", "writing score"]

GREEN = "#1b7f79"
DARK = "#3d4b5c"
ORANGE = "#e0a030"


def load_scores():
    try:
        r = requests.get(URL, timeout=30)
        r.raise_for_status()
    except requests.RequestException as e:
        raise SystemExit(f"Download failed: {e}")

    df = pd.read_csv(io.StringIO(r.text))
    for col in SUBJECTS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df.dropna(subset=SUBJECTS)


def add_labels(ax, bars, size, inside=False):
    for bar in bars:
        h = bar.get_height()
        x = bar.get_x() + bar.get_width() / 2
        if inside:
            ax.text(x, h - 3, f"{h:.1f}", ha="center", va="top", color="white",
                    fontsize=size, fontweight="bold")
        else:
            ax.text(x, h + 1, f"{h:.1f}", ha="center", va="bottom", color=DARK, fontsize=size)


def style_axis(ax):
    for side in ["top", "right", "left"]:
        ax.spines[side].set_visible(False)
    ax.set_ylim(0, 100)
    ax.yaxis.grid(True, color="#e3e6ea")
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def draw_chart(df, overall):
    names = ["Math", "Reading", "Writing"]
    subject_avg = df[SUBJECTS].mean()
    by_prep = df.groupby("test preparation course")[SUBJECTS].mean()

    fig, (left, right) = plt.subplots(1, 2, figsize=(13, 5.8),
                                      gridspec_kw={"width_ratios": [1, 1.3]})

    bars = left.bar(names, subject_avg, color=GREEN, width=0.55)
    add_labels(left, bars, 12, inside=True)
    left.axhline(overall, color=ORANGE, linestyle="--", linewidth=1.8)
    left.text(0, 0.95, f"- - -  overall average: {overall:.1f}", transform=left.transAxes,
              color="#b57a12", fontsize=11, fontweight="bold", va="top")
    left.set_title("Average score by subject", loc="left", fontsize=13, fontweight="bold", pad=12)
    left.set_ylabel("Score (out of 100)")
    style_axis(left)

    w = 0.36
    pos = [0, 1, 2]
    bars_none = right.bar([p - w / 2 for p in pos], by_prep.loc["none"], width=w, color=DARK, label="None")
    bars_done = right.bar([p + w / 2 for p in pos], by_prep.loc["completed"], width=w, color=GREEN, label="Completed")
    add_labels(right, bars_none, 9)
    add_labels(right, bars_done, 9)
    right.set_xticks(pos)
    right.set_xticklabels(names)
    right.set_title("Does the test prep course help?", loc="left", fontsize=13, fontweight="bold", pad=12)
    right.legend(title="Prep course", frameon=False, loc="upper left", ncol=2)
    style_axis(right)

    fig.suptitle(f"Student test scores ({len(df)} students)", fontsize=16,
                 fontweight="bold", x=0.02, ha="left")
    fig.text(0.02, 0.01, "Source: Students Performance in Exams dataset", fontsize=8, color="#7b8794")
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    return fig


if __name__ == "__main__":
    df = load_scores()

    df["student_avg"] = df[SUBJECTS].mean(axis=1)
    overall = df["student_avg"].mean()

    print("Students loaded:", len(df))
    print(f"Overall average score: {overall:.2f}\n")
    print("Average by subject:")
    print(df[SUBJECTS].mean().round(2).to_string())
    print("\nTop 5 students:")
    print(df.nlargest(5, "student_avg")[SUBJECTS + ["student_avg"]].round(1).to_string())

    fig = draw_chart(df, overall)
    fig.savefig("student_scores.png", dpi=200)
    print("\nChart saved as student_scores.png")

