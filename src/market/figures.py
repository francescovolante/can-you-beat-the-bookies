"""Figures of the report."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import config
from .evaluation import break_even_slippage, return_after_slippage

BLUE, RED, GREY = "#1f5fa8", "#d1495b", "#9a9a9a"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
                     "legend.frameon": False, "font.size": 10})


def save(fig, name: str) -> None:
    config.FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(config.FIGURES / f"{name}.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


def forest(development: pd.DataFrame, test: pd.DataFrame, follow_up: dict) -> None:
    labels = list(development["test"]) + ["Rule 3, 17 other leagues\n(follow-up test)"]
    y = np.arange(len(labels))[::-1]
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    for table, shift, colour, label in [(development, 0.14, GREY, "Development, 2012/13 to 2018/19"),
                                        (test, -0.14, BLUE, "Test, 2019/20 to 2025/26")]:
        ax.hlines(y[:4] + shift, table["low"] * 100, table["high"] * 100, color=colour, linewidth=2)
        ax.plot(table["return_best"] * 100, y[:4] + shift, "o", color=colour, label=label)
    ax.hlines(y[4], follow_up["low"] * 100, follow_up["high"] * 100, color=RED, linewidth=2)
    ax.plot(follow_up["return_best"] * 100, y[4], "o", color=RED, label="Follow-up, 2015/16 to 2025/26")
    ax.axvline(0, color="#666666", linewidth=1)
    ax.set_yticks(y, labels)
    ax.set_xlabel("Return per unit staked at the best odds, %, with 98.75% interval")
    ax.set_title("One rule out of four clears the bar, once it has enough bets", pad=30)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.35, 1), ncols=3, fontsize=8.5)
    save(fig, "returns")


def two_prices(chosen: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8.5, 4))
    for kind, colour, label in [("max", BLUE, "Best odds"), ("avg", RED, "Average odds")]:
        ax.plot(chosen["date"], chosen[f"profit_{kind}"].cumsum(), color=colour, label=label)
    ax.axhline(0, color="#666666", linewidth=1)
    ax.set_ylabel("Total profit, 1 unit per bet")
    ax.set_title(f"The same {len(chosen):,} bets at two prices")
    ax.legend(loc="upper left")
    save(fig, "two_prices")


def slippage(chosen: pd.DataFrame) -> None:
    grid = np.linspace(0, 0.08, 33)
    zero = break_even_slippage(chosen)
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.plot(grid * 100, [return_after_slippage(chosen, s) * 100 for s in grid], color=BLUE, linewidth=2)
    ax.axhline(0, color="#666666", linewidth=1)
    ax.plot(zero * 100, 0, "o", color=RED)
    ax.annotate(f"break-even at {zero:.1%}", (zero * 100, 0), xytext=(8, 8), textcoords="offset points", color=RED)
    ax.set(xlabel="How much worse than the best odds, %", ylabel="Return per unit staked, %")
    ax.set_title("The edge disappears with a slightly worse price")
    save(fig, "slippage")
