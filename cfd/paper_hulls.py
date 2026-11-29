"""Vardhan et al. 2023 test hulls as corpus variants (task B1).

Reads the paper's test set (reference/UUV-design-optimization/.../test_data.txt: 621 rows,
columns a b c d n theta D -- a nose, b cylinder, c tail length and d diameter in mm, n nose
exponent, theta tail angle in deg, D drag in N; row k = test index k). Picks 30 hulls at
evenly spaced ranks in fineness L/d = (a+b+c)/d, forces the five validation hulls (test
indices 12, 299, 357, 466, 594 -- each replaces the nearest selected rank, processed in
listed order so no slot is replaced twice), sorts the 30 by ascending L/d and writes:

    design/variants/paper_a/v00.json ... v09.json   (10 thinnest)
    design/variants/paper_b/v00.json ... v09.json
    design/variants/paper_c/v00.json ... v09.json   (10 fattest)
    design/variants/paper_index.csv

Run from the repo root:  python cfd/paper_hulls.py
After writing, every file is re-loaded and meshed with design/appendages.py's build() via a
`python -c` per file (sys.path.insert(0, 'design'); import appendages as ap; ap.build(d).volume());
each hull must build with positive volume, then a summary table is printed.

numpy + standard library only. The reference repo (GPL-3.0) is only read for data, no code copied.
"""
import csv
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, 'reference', 'UUV-design-optimization',
                    'trained_NN_surrogate_and_optim_in_loop', 'data', 'dataware', 'test_data.txt')
OUT = os.path.join(ROOT, 'design', 'variants')
BASES = ('paper_a', 'paper_b', 'paper_c')      # ascending L/d: thinnest 10, middle 10, fattest 10
FORCED = (12, 299, 357, 466, 594)               # validation hulls that must be included
N_SELECT = 30

# the per-file check, run as `python -c` from the repo root exactly as the existing code imports appendages
CHECK_CODE = ("import sys, json\n"
              "sys.path.insert(0, 'design')\n"
              "import appendages as ap\n"
              "d = json.load(open(sys.argv[1]))\n"
              "print(ap.build(d).volume())\n")


def load_rows():
    """The 621 test rows as a dict of arrays plus per-row fineness L/d."""
    a, b, c, d, n, theta, D = np.loadtxt(DATA).T
    rows = dict(a=a, b=b, c=c, d=d, n=n, theta=theta, D=D)
    rows['Ld'] = (a + b + c) / d
    return rows


def select(rows):
    """Test indices of the 30 selected hulls, ascending in L/d (see module docstring)."""
    n_rows = len(rows['a'])
    ld = rows['Ld']
    order = np.argsort(ld, kind='stable')                  # sorted positions -> test indices
    pos = np.empty(n_rows, dtype=int)                       # test index -> sorted position
    pos[order] = np.arange(n_rows)
    ranks = np.linspace(0, n_rows - 1, N_SELECT).round().astype(int)
    sel = ranks.copy()                                      # selected sorted positions
    replaced = set()
    for k in FORCED:
        p = int(pos[k])
        j = min((j for j in range(N_SELECT) if j not in replaced),
                key=lambda j: (abs(int(ranks[j]) - p), j))  # nearest still-unreplaced rank
        sel[j] = p
        replaced.add(j)
    chosen = sorted(order[sel].tolist(), key=lambda k: (ld[k], k))
    assert len(set(chosen)) == N_SELECT and all(k in chosen for k in FORCED)
    return chosen


def design_json(base, index, k, rows):
    """One variant JSON in the same structure as design/variants/myring_slender_ld15/v00.json."""
    g = lambda key: float(rows[key][k])
    return {
        "category": "myring",
        "hull": {"family": "myring",
                 "params": {"a": g('a') / 1000, "b": g('b') / 1000, "c": g('c') / 1000,
                            "d": g('d') / 1000, "n": g('n'), "theta_deg": g('theta')}},
        "fins": [],
        "provenance": {"source": "vardhan_data", "status": "verified",
                       "note": f"Vardhan 2023 test hull {k}, bare as in the paper"},
        "variant": {"base": base, "index": index,
                    "features": {"a_mm": g('a'), "b_mm": g('b'), "c_mm": g('c'), "d_mm": g('d'),
                                 "n": g('n'), "theta_deg": g('theta'), "L_over_d": float(rows['Ld'][k]),
                                 "test_index": k, "paper_drag_N": g('D')},
                    "redraws": 0, "split": "paper"}}


def write_all():
    """Write the 30 variant JSONs and paper_index.csv; returns one record per written file."""
    rows = load_rows()
    chosen = select(rows)
    records = []
    for i, k in enumerate(chosen):
        base = BASES[i // 10]
        index = i % 10
        folder = os.path.join(OUT, base)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f'v{index:02d}.json')
        with open(path, 'w') as f:
            json.dump(design_json(base, index, k, rows), f, indent=1)
            f.write('\n')
        records.append(dict(base=base, index=index, test_index=k, path=path,
                            L_over_d=float(rows['Ld'][k]), a_mm=float(rows['a'][k]),
                            b_mm=float(rows['b'][k]), c_mm=float(rows['c'][k]),
                            d_mm=float(rows['d'][k]), n=float(rows['n'][k]),
                            theta_deg=float(rows['theta'][k]), paper_drag_N=float(rows['D'][k])))
    csv_path = os.path.join(OUT, 'paper_index.csv')
    with open(csv_path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['base', 'index', 'test_index', 'L_over_d', 'a_mm', 'b_mm', 'c_mm', 'd_mm',
                    'n', 'theta_deg', 'paper_drag_N'])
        for r in records:
            w.writerow([r['base'], r['index'], r['test_index'], r['L_over_d'], r['a_mm'], r['b_mm'],
                        r['c_mm'], r['d_mm'], r['n'], r['theta_deg'], r['paper_drag_N']])
    print(f'wrote {len(records)} variant JSONs to {os.path.relpath(OUT, ROOT)}/paper_[abc]/ '
          f'and {os.path.relpath(csv_path, ROOT)}')
    return records


def check(records):
    """Re-load every written file with appendages.build() in a `python -c` subprocess and print a summary."""
    print('\nchecking every written file with design/appendages.py build():')
    table = []
    for r in records:
        rel = os.path.relpath(r['path'], ROOT)
        out = subprocess.run([sys.executable, '-c', CHECK_CODE, rel], cwd=ROOT,
                             capture_output=True, text=True)
        if out.returncode != 0:
            raise RuntimeError(f'{rel}: build failed\n{out.stderr}')
        vol = float(out.stdout.strip().splitlines()[-1])
        if not vol > 0:
            raise RuntimeError(f'{rel}: non-positive volume {vol}')
        table.append((r['base'], os.path.basename(r['path']), r['test_index'], r['L_over_d'],
                      r['paper_drag_N'], vol))
        print(f'  {rel:42s} test_index={r["test_index"]:3d}  volume={vol:.6e} m^3')
    print('\nsummary:')
    print(f'  {"base":8s} {"file":6s} {"test":>4s} {"L/d":>7s} {"D_paper_N":>9s} {"volume_m3":>12s}')
    for base, fname, k, ld, drag, vol in table:
        print(f'  {base:8s} {fname:6s} {k:4d} {ld:7.3f} {drag:9.4f} {vol:12.6e}')
    print(f'\nOK: {len(table)}/30 hulls built with positive volume')


def main():
    check(write_all())


if __name__ == '__main__':
    main()
