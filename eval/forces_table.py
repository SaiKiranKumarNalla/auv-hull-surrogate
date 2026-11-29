"""Forces/moments table for the CFD corpus (task C1).

Input: a folder tree <root>/<shape>/<condition>/ (local copy of
gs://auv-corpus-38d46958/<prefix>_small/), each run folder holding case.json,
mesh_gate.txt, result_gate.txt and postProcessing/forces/0/{force,moment}.dat.
Output: one CSV row per run with CFD-axis and body-axis mean forces/moments
(last 100 iterations), the body-axis values as coefficients, the drag band,
and every recipe feature as f_<key>.

Usage:
    python eval/forces_table.py <root> <out.csv>
    python eval/forces_table.py --selftest
"""
import argparse
import csv
import json
import re
import tempfile
from pathlib import Path

import numpy as np

BASE_COLS = ['shape', 'design', 'variant', 'split', 'yaw_deg', 'pitch_deg', 'Re',
             'mesh_gate', 'result_gate', 'n_iter',
             'Fx', 'Fy', 'Fz', 'Mx', 'My', 'Mz',
             'Fx_b', 'Fy_b', 'Fz_b', 'Mx_b', 'My_b', 'Mz_b',
             'CX', 'CY', 'CZ', 'CK', 'CM', 'CN', 'band_pct']
NAN = float('nan')
WINDOW = 100          # iterations averaged at the end of the run


def shift_moment(M, F, r):
    """Moment about the origin -> moment about point r: M - cross(r, F)."""
    return np.asarray(M, dtype=float) - np.cross(np.asarray(r, dtype=float), np.asarray(F, dtype=float))


def read_dat(path):
    """Parse an OpenFOAM force/moment .dat file -> (n, 10) array [iter, 9 components].

    Returns None if the file is missing or has no data lines.
    """
    if not path.is_file():
        return None
    rows = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        try:
            vals = [float(v) for v in line.replace('(', ' ').replace(')', ' ').split()]
        except ValueError:
            continue
        if len(vals) == 10:
            rows.append(vals)
    return np.array(rows) if rows else None


def read_gate(path):
    """First word of a gate file, e.g. PASS, WARN_layers79.1, FAIL_band."""
    if not path.is_file():
        return 'MISSING'
    m = re.search(r'\S+', path.read_text())
    return m.group(0) if m else 'MISSING'


def build_row(shape, case_dir):
    """One table row for a single run folder."""
    meta = json.loads((case_dir / 'case.json').read_text())
    R = np.array(meta.get('R', np.eye(3)), dtype=float)      # body -> CFD, V_cfd = V_body @ R.T
    variant = meta.get('recipe_json', {}).get('variant', {})
    row = {'shape': shape, 'design': meta.get('design', ''), 'variant': meta.get('variant', ''),
           'split': variant.get('split', ''),
           'yaw_deg': meta.get('yaw_deg', NAN), 'pitch_deg': meta.get('pitch_deg', NAN),
           'Re': meta.get('Re', NAN),
           'mesh_gate': read_gate(case_dir / 'mesh_gate.txt'),
           'result_gate': read_gate(case_dir / 'result_gate.txt')}
    F = read_dat(case_dir / 'postProcessing' / 'forces' / '0' / 'force.dat')
    M = read_dat(case_dir / 'postProcessing' / 'forces' / '0' / 'moment.dat')
    if F is None or M is None:                                # never skipped silently
        row['result_gate'] = 'MISSING'
        for k in BASE_COLS[9:]:
            row[k] = NAN
    else:
        Fw, Mw = F[-WINDOW:], M[-WINDOW:]                     # last 100 iterations
        Fm, Mm = Fw[:, 1:4].mean(axis=0), Mw[:, 1:4].mean(axis=0)
        Fb, Mb = R.T @ Fm, R.T @ Mm                           # body axes: F_b = R.T @ F
        q = 0.5 * meta.get('rho', 1.0) * meta.get('U', 1.0) ** 2
        S, L = meta.get('S_wet', NAN), meta.get('L', 1.0)
        C, Cm = Fb / (q * S), Mb / (q * S * L)
        fx = Fw[:, 1]                                         # total drag over the window
        row.update(n_iter=int(F[-1, 0]),
                   **dict(zip(('Fx', 'Fy', 'Fz'), Fm)), **dict(zip(('Mx', 'My', 'Mz'), Mm)),
                   **dict(zip(('Fx_b', 'Fy_b', 'Fz_b'), Fb)), **dict(zip(('Mx_b', 'My_b', 'Mz_b'), Mb)),
                   **dict(zip(('CX', 'CY', 'CZ'), C)), **dict(zip(('CK', 'CM', 'CN'), Cm)),
                   band_pct=100.0 * (fx.max() - fx.min()) / abs(fx.mean()) if fx.mean() != 0 else NAN)
    for k, v in variant.get('features', {}).items():
        row['f_' + str(k)] = v
    return row


def build_table(root, out_csv):
    """Scan <root>/<shape>/<condition>/ and write the CSV; returns the rows."""
    root = Path(root)
    rows = [build_row(c.parent.parent.name, c.parent) for c in sorted(root.glob('*/*/case.json'))]
    feat_cols = sorted({k for r in rows for k in r if k.startswith('f_')})
    cols = BASE_COLS + feat_cols
    with open(out_csv, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, '') for c in cols})
    return rows


def selftest():
    """Fake case with yaw 10 deg and constant forces; check the body-axis transform."""
    with tempfile.TemporaryDirectory() as tmp:
        yaw = 10.0
        c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
        R = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])   # body -> CFD, as in cfd/corpus_case.py
        F_b = np.array([0.012, -0.003, 0.0008])
        M_b = np.array([1e-5, 2e-5, -3e-5])
        F_cfd, M_cfd = R @ F_b, R @ M_b
        n = 150
        case = Path(tmp) / 'myshape' / 'yaw10_Re1e6'
        (case / 'postProcessing' / 'forces' / '0').mkdir(parents=True)
        with open(case / 'postProcessing' / 'forces' / '0' / 'force.dat', 'w') as f:
            f.write('# iter  total  pressure  viscous\n')
            for i in range(1, n + 1):
                f.write(f'{i} ({F_cfd[0]:.12g} {F_cfd[1]:.12g} {F_cfd[2]:.12g}) '
                        f'({F_cfd[0]:.12g} {F_cfd[1]:.12g} {F_cfd[2]:.12g}) (0 0 0)\n')
        with open(case / 'postProcessing' / 'forces' / '0' / 'moment.dat', 'w') as f:
            f.write('# iter  total  pressure  viscous\n')
            for i in range(1, n + 1):
                f.write(f'{i} ({M_cfd[0]:.12g} {M_cfd[1]:.12g} {M_cfd[2]:.12g}) '
                        f'({M_cfd[0]:.12g} {M_cfd[1]:.12g} {M_cfd[2]:.12g}) (0 0 0)\n')
        meta = dict(design='myshape', variant='v00', orientation='yaw10', yaw_deg=yaw, pitch_deg=0.0,
                    Re=1e6, U=1.0, rho=1.0, L=1.0, S_wet=0.8, volume=0.02, R=R.tolist(),
                    recipe_json=dict(variant=dict(split='unseen_variant', features=dict(ld=15.0, t=0.1))))
        (case / 'case.json').write_text(json.dumps(meta))
        (case / 'mesh_gate.txt').write_text('PASS\n')
        (case / 'result_gate.txt').write_text('PASS\n')
        case2 = Path(tmp) / 'myshape' / 'front_Re1e6'         # no force files -> MISSING row
        case2.mkdir(parents=True)
        (case2 / 'case.json').write_text(json.dumps({**meta, 'orientation': 'front', 'yaw_deg': 0.0}))
        (case2 / 'mesh_gate.txt').write_text('PASS\n')
        (case2 / 'result_gate.txt').write_text('FAIL_band\n')

        out = Path(tmp) / 'table.csv'
        rows = build_table(tmp, out)
        assert len(rows) == 2, rows
        r = next(r for r in rows if r['result_gate'] == 'PASS')
        np.testing.assert_allclose([r['Fx'], r['Fy'], r['Fz']], F_cfd, rtol=1e-9)
        np.testing.assert_allclose([r['Fx_b'], r['Fy_b'], r['Fz_b']], F_b, rtol=1e-9)
        np.testing.assert_allclose([r['Mx_b'], r['My_b'], r['Mz_b']], M_b, rtol=1e-9)
        q = 0.5 * 1.0 * 1.0 ** 2
        np.testing.assert_allclose([r['CX'], r['CY'], r['CZ']], F_b / (q * 0.8), rtol=1e-9)
        np.testing.assert_allclose([r['CK'], r['CM'], r['CN']], M_b / (q * 0.8 * 1.0), rtol=1e-9)
        assert r['n_iter'] == n and abs(r['band_pct']) < 1e-12   # constant force -> zero band
        assert r['split'] == 'unseen_variant' and r['f_ld'] == 15.0 and r['f_t'] == 0.1
        rm = next(r for r in rows if r['result_gate'] == 'MISSING')
        assert np.isnan(rm['Fx']) and np.isnan(rm['CX']) and np.isnan(rm['band_pct'])
        lines = out.read_text().splitlines()
        assert lines[0].split(',')[:len(BASE_COLS)] == BASE_COLS and 'f_ld' in lines[0].split(',')
        assert any(ln.split(',')[BASE_COLS.index('result_gate')] == 'MISSING' for ln in lines[1:])
        M0, F, r0 = np.array([0.0, 0.0, 5.0]), np.array([0.0, 1.0, 0.0]), np.array([1.0, 0.0, 0.0])
        np.testing.assert_allclose(shift_moment(M0, F, r0), M0 - np.cross(r0, F))
        print(f'selftest OK: {len(rows)} rows, body-axis forces/moments recovered at yaw {yaw} deg, '
              f'MISSING row and shift_moment verified')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('root', nargs='?', help='corpus root with <root>/<shape>/<condition>/ runs')
    p.add_argument('out', nargs='?', help='output CSV path')
    p.add_argument('--selftest', action='store_true', help='run the built-in self-test and exit')
    a = p.parse_args(argv)
    if a.selftest:
        selftest()
    elif a.root and a.out:
        rows = build_table(a.root, a.out)
        print(f'wrote {len(rows)} rows -> {a.out}')
    else:
        p.error('give <root> <out.csv>, or use --selftest')


if __name__ == '__main__':
    main()
