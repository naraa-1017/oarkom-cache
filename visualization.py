"""visualization.py - Grafik hasil eksperimen (matplotlib; opsional)."""
import os


def _plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except ImportError:
        return None


def plot_hit_amat(rows, workloads, designs, path):
    plt = _plt()
    if plt is None:
        print("[info] matplotlib belum terpasang; grafik dilewati (pip install matplotlib)")
        return False
    get = {(r["workload"], r["design"]): r for r in rows}
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    w = 0.8 / len(designs)
    for i, d in enumerate(designs):
        xs = [k + i * w for k in range(len(workloads))]
        ax[0].bar(xs, [get[(wl, d)]["hit_rate"] for wl in workloads], w, label=d)
        ax[1].bar(xs, [get[(wl, d)]["amat"] for wl in workloads], w, label=d)
    for a, t in zip(ax, ["Hit rate (%)", "AMAT model (siklus)"]):
        a.set_xticks([k + w * (len(designs) - 1) / 2 for k in range(len(workloads))])
        a.set_xticklabels(workloads)
        a.set_title(t)
        a.grid(axis="y", alpha=0.3)
    ax[0].legend()
    fig.tight_layout()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return True


def plot_miss_breakdown(rows, workloads, designs, path):
    plt = _plt()
    if plt is None:
        return False
    get = {(r["workload"], r["design"]): r for r in rows}
    labels, comp, conf, cap = [], [], [], []
    for wl in workloads:
        for d in designs:
            r = get[(wl, d)]
            labels.append(f"{wl[:4]}\n{d}")
            comp.append(r["compulsory"]); conf.append(r["conflict"]); cap.append(r["capacity"])
    fig, a = plt.subplots(figsize=(10, 3.8))
    a.bar(labels, comp, label="compulsory")
    a.bar(labels, conf, bottom=comp, label="conflict")
    a.bar(labels, cap, bottom=[x + y for x, y in zip(comp, conf)], label="capacity")
    a.set_ylabel("jumlah miss")
    a.set_title("Klasifikasi miss")
    a.legend()
    a.tick_params(axis="x", labelsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return True
