"""Cluster bootstrap. Each sampled original carries all its variants and arms."""

import numpy as np

VERSIONS = ("Rules", "LLM", "Hybrid")
NAMES = ("Agreement", "Recall", "False alarm rate", "Precision", "Kappa")


def prediction(r, version):
    if version == "Rules" or (version == "Hybrid" and r["group"] == "clear"):
        return r["rule"]
    return r["llm"]


def metrics(counts):
    tn, fp, fn, tp = np.asarray(counts, dtype=float).T
    total = tn + fp + fn + tp
    with np.errstate(divide="ignore", invalid="ignore"):
        agreement = (tp + tn) / total
        expected = ((tn + fp) * (tn + fn) + (fn + tp) * (fp + tp)) / total**2
        return np.stack(
            [
                agreement,
                tp / (tp + fn),
                fp / (tn + fp),
                tp / (tp + fp),
                (agreement - expected) / (1 - expected),
            ],
            axis=-1,
        )


def bootstrap(rows, draws=2000):
    ids = sorted({r["original"] for r in rows})
    if not ids:
        raise ValueError("No settled rows")
    index = {v: i for i, v in enumerate(ids)}
    rng = np.random.default_rng(42)
    samples = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=draws)
    return index, np.vstack([np.ones(len(ids), int), samples])


def evaluate(rows, version, design, weighted=False):
    index, samples = design
    total = np.zeros((len(samples), 4))
    for stratum in sorted({r["stratum"] for r in rows}):
        subset = [r for r in rows if r["stratum"] == stratum]
        cells = np.zeros((len(index), 5), int)
        for r in subset:
            cell = 2 * (r["human"] == "yes") + (prediction(r, version) == "yes")
            cells[index[r["original"]], cell] += 1
            cells[index[r["original"]], 4] += 1
        counts = samples @ cells
        if weighted:
            sizes = {r["size"] for r in subset}
            if len(sizes) != 1:
                raise ValueError("Inconsistent stratum sizes")
            with np.errstate(invalid="ignore"):
                total += counts[:, :4] * sizes.pop() / counts[:, 4, None]
        else:
            total += counts[:, :4]
    return metrics(total), total[0]


def interval(values, percent=True):
    scale = 100 if percent else 1

    def fmt(x):
        return f"{x*scale:.1f}%" if percent else f"{x:.3f}"

    if not np.isfinite(values[0]):
        return "NA"
    finite = values[1:][np.isfinite(values[1:])]
    if not len(finite):
        return fmt(values[0]) + " [NA]"
    lo, hi = np.quantile(finite, [0.025, 0.975])
    return f"{fmt(values[0])} [{fmt(lo)}, {fmt(hi)}]"
