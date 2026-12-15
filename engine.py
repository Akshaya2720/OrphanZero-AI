"""CPU reference methods. Labels never enter feature construction."""

import io
import numpy as np
from PIL import Image
from sklearn.cluster import DBSCAN
from sklearn.decomposition import PCA
from sklearn.metrics import (
    pairwise_distances,
    auc,
    precision_recall_curve,
    adjusted_rand_score,
    roc_auc_score,
    average_precision_score,
    precision_recall_fscore_support,
)

VERSION = "slice-grid-1"


def phantom(kind, i):
    rng = np.random.default_rng(83 + i)
    y, x = np.mgrid[-1:1:192j, -1:1:192j]
    x += rng.normal(0, 0.017)
    r = (x / 0.79) ** 2 + (y / 0.93) ** 2
    a = (r < 1) * 0.26 + (r < 0.91) * 0.44 - (r < 0.82) * 0.19
    a += (
        0.11 * np.cos(32 * np.sqrt(r) + 2 * np.sin(12 * x) * np.cos(9 * y)) * (r < 0.81)
    )
    a -= 0.29 * (((abs(x) - 0.12) ** 2 / 0.005 + y * y / 0.043) < 1)
    if kind == "B":
        a += 0.34 * ((x + 0.38) ** 2 + (y - 0.28) ** 2 < 0.044)
    if kind == "C":
        a += 0.40 * ((x - 0.38) ** 2 + (y + 0.24) ** 2 < 0.055)
    return np.uint16(np.clip(a + rng.normal(0, 0.022, r.shape), 0, 1) * 4095)


def features(a):
    if a.ndim != 2 or min(a.shape) < 32 or not np.isfinite(a).all():
        raise ValueError("Expected a finite grayscale slice at least 32 × 32.")
    l, h = np.percentile(a, [1, 99.8])
    if h <= l:
        raise ValueError("Insufficient contrast.")
    im = Image.fromarray(np.uint8(np.clip((a.astype(float) - l) / (h - l), 0, 1) * 255))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    v = np.asarray(im.resize((12, 12), Image.Resampling.BOX), float).flatten() / 255
    return buf.getvalue(), v.tolist()


def patients(rows):
    groups = {}
    for r in rows:
        groups.setdefault(r["patient"], []).append(r)
    data = []
    for p, g in groups.items():
        if len({r["category"] for r in g}) != 1:
            raise ValueError("Conflicting labels for " + p)
        data.append(
            dict(
                patient=p,
                category=g[0]["category"],
                scanner=", ".join(sorted({row["scanner"] for row in g})),
                id=g[0]["id"],
                vector=np.mean([r["vector"] for r in g], axis=0),
            )
        )
    return data


def dist(x, y=None):
    return pairwise_distances(x, y) / np.sqrt(x.shape[1])


def radius(x):
    d = dist(x)
    np.fill_diagonal(d, np.inf)
    return max(float(np.quantile(d.min(1), 0.95)), 1e-6)


def cluster(x, eps):
    return DBSCAN(eps=eps, min_samples=3, metric="precomputed").fit_predict(dist(x))


def project(x, fit):
    return PCA(2, svd_solver="full").fit(fit).transform(x).tolist()


def explore(rows, selected):
    cases = patients(rows)
    if len(cases) < 4:
        raise ValueError("Index at least four distinct subjects.")
    x = np.stack([r.pop("vector") for r in cases])
    d = dist(x)
    np.fill_diagonal(d, np.inf)
    eps = radius(x)
    labels = cluster(x, eps)
    pts = project(x, x)
    for i, r in enumerate(cases):
        r.update(
            xy=pts[i],
            group=int(labels[i]),
            score=float(d[i].min()),
            flag=bool(d[i].min() > eps),
        )
    matches = []
    if selected:
        q = next(r for r in rows if r["id"] == selected)
        for case, s in zip(cases, dist(np.array([q["vector"]]), x)[0]):
            if case["patient"] != q["patient"]:
                matches.append(dict(**case, similarity=float(1 - s)))
    return dict(
        points=cases,
        matches=sorted(matches, key=lambda r: -r["similarity"])[:8],
        cutoff=eps,
        stability=adjusted_rand_score(labels, cluster(x, eps * 1.15)),
    )


def experiment(rows, hidden):
    cases = patients(rows)
    groups = sorted({r["category"] for r in cases})
    if not all(groups) or hidden not in groups or len(groups) < 3:
        raise ValueError(
            "Need at least three labelled categories including the withheld one."
        )
    rng = np.random.default_rng(37)
    train, test = [], []
    for g in groups:
        ids = [i for i, c in enumerate(cases) if c["category"] == g]
        if len(ids) < 6:
            raise ValueError("Need six distinct subjects per category.")
        rng.shuffle(ids)
        n = 0 if g == hidden else int(len(ids) * 0.67)
        train.extend(ids[:n])
        test.extend(ids[n:])
    rng.shuffle(test)
    x = np.stack([r["vector"] for r in cases])
    ref, z = x[train], x[test]
    scores = dist(z, ref).min(1)
    threshold = radius(ref)
    pred = scores > threshold
    base = abs(z.mean(1) - ref.mean())
    labels = cluster(z, threshold)
    coords = project(z, ref)
    nn = dist(z)
    np.fill_diagonal(nn, np.inf)
    # Unblind only for evaluation.
    truth = np.array([cases[i]["category"] for i in test])
    y = truth == hidden
    p, r, f, _ = precision_recall_fscore_support(
        y, pred, average="binary", zero_division=0
    )
    core = labels >= 0
    purity = (
        sum(
            np.unique(truth[labels == k], return_counts=True)[1].max()
            for k in set(labels[core])
        )
        / core.sum()
        if core.any()
        else None
    )
    prec, rec, _ = precision_recall_curve(y, scores)
    scanners = np.array([cases[i]["scanner"] for i in test])
    strata = []
    for device in sorted(set(scanners)):
        mask = scanners == device
        strata.append(
            dict(
                device=str(device),
                total=int(mask.sum()),
                withheld=int(y[mask].sum()),
                flagged=int(pred[mask].sum()),
            )
        )
    metrics = dict(
        AUPRC=auc(rec, prec),
        AUROC=roc_auc_score(y, scores),
        Average_precision=average_precision_score(y, scores),
        Precision=p,
        Recall=r,
        F1=f,
        False_positive_rate=pred[~y].mean(),
        ARI=adjusted_rand_score(truth, labels),
        Purity=purity,
        Coverage=core.mean(),
        Precision_at_3=(truth[nn.argsort()[:, :3]] == truth[:, None]).mean(),
        Mean_intensity_AUROC=roc_auc_score(y, base),
    )
    return dict(
        model=VERSION,
        seed=37,
        strata=strata,
        composition={
            g: dict(
                train=sum(cases[i]["category"] == g for i in train),
                test=int((truth == g).sum()),
            )
            for g in groups
        },
        hidden=hidden,
        cutoff=threshold,
        metrics={k: float(v) if v is not None else None for k, v in metrics.items()},
        training=[cases[i]["patient"] for i in train],
        points=[
            dict(
                patient=cases[i]["patient"],
                category=cases[i]["category"],
                scanner=cases[i]["scanner"],
                xy=coords[j],
                score=float(scores[j]),
                group=int(labels[j]),
                flag=bool(pred[j]),
            )
            for j, i in enumerate(test)
        ],
    )
