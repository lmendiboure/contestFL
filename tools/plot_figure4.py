"""Regenerate Figure 4 from the three-fault recovery trials."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import csv, io, zipfile, statistics as st
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size': 8, 'pdf.fonttype': 42, 'font.family': 'DejaVu Sans'})
fig, axs = plt.subplots(1, 3, figsize=(4.45, 1.92), sharey=True)
z = zipfile.ZipFile(Path(__file__).resolve().parents[1] / 'results/reference/recovery_2026_12/paired.zip')
for ax, n in zip(axs, [25, 100, 500]):
    r = list(csv.DictReader(io.StringIO(z.read(f'n{n}/faults_3/causal_chain_raw.csv').decode())))
    t = {(x['seed'], x['design']): float(x['wall_ms']) / 1000 for x in r}
    if len(t) != 45 or len(r) != 45 or len(set((seed for seed, design in t))) != 15 or (set((d for seed, d in t)) != {'abort_restart', 'cached_restart', 'contestfl'}):
        raise ValueError(f'Expected 15 complete triples for {n} clients')
    for idx, (key, col, m) in enumerate([('cached_restart', '#00766e', 'o'), ('abort_restart', '#94421d', '^')]):
        v = sorted((t[s, key] - t[s, 'contestfl'] for s, d in t if d == key))
        print(n, key, st.median(v), min(v), max(v))
        ax.scatter([idx + (i * 7 % 15 - 7) * 0.035 for i in range(15)], v, c=col, s=10, marker=m, alpha=0.72, linewidths=0)
        ax.hlines(st.median(v), idx - 0.34, idx + 0.34, lw=1.25, color='#172b44')
    ax.set(xticks=[0, 1], xticklabels=['Cached', 'Full'], xlim=(-0.48, 1.48), ylim=(0, 86), title=f'{n} clients')
    ax.tick_params(length=0, pad=3)
    ax.grid(axis='y', color='#d9e2e8', lw=0.6)
    ax.set_axisbelow(True)
    for side in ['top', 'right', 'left']:
        ax.spines[side].set_visible(False)
axs[0].set_ylabel('Time saved (s)')
fig.tight_layout(pad=0.45, w_pad=0.6)
plt.savefig('fig_paired_recovery_time.pdf')
