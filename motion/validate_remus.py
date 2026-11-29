"""Validate motion/remus.py against the published REMUS 100 cases of
Prestero (2001).

Runs the three ``validation_targets`` of ``motion/remus_prestero2001.json``
with the initial conditions of that file (u = 1.54 m/s, phi = -5 deg, rest 0),
prints a comparison table (case | quantity | our value | published | within
tolerance?) and saves one PNG per case to ``results/motion/`` with yaw rate,
pitch and depth vs time.  Also prints the steady turning diameter of the
+4 deg rudder case (report only, no published target).

The script always exits with code 0, even if a case fails -- the
orchestrator decides what a failure means.

Run from the repo root:

    python motion/validate_remus.py
"""

import math
import os
import re
import sys

import numpy as np

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from motion.remus import RemusModel, load_params
except ImportError:  # running from inside the motion/ directory
    from remus import RemusModel, load_params

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_DIR = os.path.join(REPO_ROOT, "results", "motion")


# ---------------------------------------------------------------------------
# Parsing of the JSON target descriptions (no numbers are hard-coded; every
# number below is extracted from remus_prestero2001.json).
# ---------------------------------------------------------------------------

def parse_schedule(text):
    """Parse an input description such as
    ``"0 for 10 s, delta_r = +4 deg for 25 s, then -4 deg for 30 s (Sec. 8.3)"``
    into a list of segments ``(t0, t1, delta_s, delta_r)`` [s, rad]."""
    text = re.sub(r"\(.*?\)", "", text)  # drop the "(Sec. 8.3)" reference
    segments = []
    t0 = 0.0
    ds = dr = 0.0
    last_ctrl = None
    for part in re.split(r",|then", text):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"^0\s+for\s+([\d.]+)\s*s$", part)
        if m:
            dur = float(m.group(1))
            segments.append((t0, t0 + dur, ds, dr))
            t0 += dur
            continue
        m = re.match(r"^(?:(delta_[sr])\s*=\s*)?([+-]?\d+(?:\.\d+)?)\s*deg"
                     r"\s+for\s+([\d.]+)\s*s$", part)
        if not m:
            raise ValueError("cannot parse input segment: %r" % part)
        ctrl = m.group(1) or last_ctrl
        if ctrl not in ("delta_s", "delta_r"):
            raise ValueError("no control surface in input segment: %r" % part)
        val = math.radians(float(m.group(2)))
        dur = float(m.group(3))
        if ctrl == "delta_s":
            ds = val
        else:
            dr = val
        last_ctrl = ctrl
        segments.append((t0, t0 + dur, ds, dr))
        t0 += dur
    if not segments:
        raise ValueError("empty input schedule: %r" % text)
    return segments


def make_inputs_fn(segments):
    """Build ``inputs_fn(t) -> (delta_s, delta_r)`` [rad] from segments."""
    def inputs_fn(t):
        for (t0, t1, ds, dr) in segments:
            if t0 <= t < t1:
                return (ds, dr)
        return (segments[-1][2], segments[-1][3])
    return inputs_fn


def parse_tolerance(text):
    """``"+-20 %"`` -> 0.20."""
    m = re.search(r"\+-(\d+(?:\.\d+)?)\s*%", text)
    if not m:
        raise ValueError("cannot parse tolerance: %r" % text)
    return float(m.group(1)) / 100.0


def parse_yaw_target(published):
    """``"steady yaw rate about -10 deg/s ..."`` -> -10.0 [deg/s]."""
    m = re.search(r"steady yaw rate about ([+-]?\d+(?:\.\d+)?)\s*deg/s",
                  published)
    if not m:
        raise ValueError("cannot parse yaw-rate target: %r" % published)
    return float(m.group(1))


def parse_depth_target(published):
    """``"depth change about -0.5 m ..."`` -> -0.5 [m]."""
    m = re.search(r"depth change about ([+-]?\d+(?:\.\d+)?)\s*m", published)
    if not m:
        raise ValueError("cannot parse depth target: %r" % published)
    return float(m.group(1))


def parse_pitch_target(published):
    """``"pitch about +20 to +25 deg ..."`` -> (20.0, 25.0) [deg]."""
    m = re.search(r"pitch about ([+-]?\d+(?:\.\d+)?) to ([+-]?\d+(?:\.\d+)?)"
                  r"\s*deg", published)
    if not m:
        raise ValueError("cannot parse pitch target: %r" % published)
    return float(m.group(1)), float(m.group(2))


def parse_eval_time(published, default):
    """``"... at t = 4 s ..."`` -> 4.0 [s]; ``default`` if absent."""
    m = re.search(r"at t = (\d+(?:\.\d+)?)\s*s", published)
    return float(m.group(1)) if m else default


# ---------------------------------------------------------------------------
# Measurement of the simulated cases.
# ---------------------------------------------------------------------------

def first_active_segment(segments, ctrl):
    """First segment in which the given control (delta_s/delta_r) is
    non-zero: returns (t0, t1)."""
    for (t0, t1, ds, dr) in segments:
        if (dr if ctrl == "delta_r" else ds) != 0.0:
            return t0, t1
    raise ValueError("no active %s segment" % ctrl)


def steady_mean(t, series, t0, t1):
    """Mean of ``series`` over the last 20 % of the window [t0, t1]."""
    w0 = t1 - 0.2 * (t1 - t0)
    mask = (t >= w0) & (t <= t1)
    return float(np.mean(series[mask]))


def measure_case(case, target, segments, t, X):
    """Return a list of rows, each
    (quantity, our_value, published_str, within_tolerance)."""
    tol = parse_tolerance(target["tolerance"])
    published = target["published"]
    rows = []
    if "rudder" in case:
        t0, t1 = first_active_segment(segments, "delta_r")
        r_ss = math.degrees(steady_mean(t, X[:, 5], t0, t1))
        target_r = parse_yaw_target(published)
        ok = abs(r_ss - target_r) <= tol * abs(target_r)
        rows.append(("steady yaw rate [deg/s]", r_ss,
                     "%.1f deg/s (+-%.0f %%)" % (target_r, tol * 100.0), ok))
    elif "pitch" in case:
        t_e = parse_eval_time(published, t[-1])
        idx = int(np.argmin(np.abs(t - t_e)))
        dz = float(X[idx, 8] - X[0, 8])
        pitch = math.degrees(float(X[idx, 10]))
        target_dz = parse_depth_target(published)
        lo, hi = parse_pitch_target(published)
        target_pitch = 0.5 * (lo + hi)
        ok_dz = abs(dz - target_dz) <= tol * abs(target_dz)
        ok_pitch = abs(pitch - target_pitch) <= tol * abs(target_pitch)
        rows.append(("depth change at t = %g s [m]" % t_e, dz,
                     "%.1f m (+-%.0f %%)" % (target_dz, tol * 100.0), ok_dz))
        rows.append(("pitch at t = %g s [deg]" % t_e, pitch,
                     "%g to %g deg, mid %.1f (+-%.0f %%)"
                     % (lo, hi, target_pitch, tol * 100.0), ok_pitch))
    else:
        raise ValueError("unknown validation case: %r" % case)
    return rows


def turning_diameter(segments, t, X):
    """Steady turning diameter D = 2 |u| / |r| of the first active rudder
    phase (report only; no published target)."""
    t0, t1 = first_active_segment(segments, "delta_r")
    u_ss = steady_mean(t, X[:, 0], t0, t1)
    r_ss = steady_mean(t, X[:, 5], t0, t1)
    if r_ss == 0.0:
        return math.inf
    return 2.0 * abs(u_ss) / abs(r_ss)


# ---------------------------------------------------------------------------
# Plotting.
# ---------------------------------------------------------------------------

def plot_case(case, t, X, path):
    """One PNG per case: yaw rate, pitch and depth vs time."""
    fig, axes = plt.subplots(3, 1, figsize=(8, 9), sharex=True)
    axes[0].plot(t, np.rad2deg(X[:, 5]))
    axes[0].set_ylabel("yaw rate r [deg/s]")
    axes[0].set_title(case)
    axes[1].plot(t, np.rad2deg(X[:, 10]))
    axes[1].set_ylabel("pitch [deg]")
    axes[2].plot(t, X[:, 8])
    axes[2].set_ylabel("depth z [m]")
    axes[2].set_xlabel("t [s]")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---------------------------------------------------------------------------
# Main.
# ---------------------------------------------------------------------------

def main():
    """Reference = trimmed vehicle (B = W, decision 2026-11-30, plan/DECISIONS.md);
    the thesis W/B (9 N net buoyancy, Table A.1) is run as a sensitivity case."""
    import copy
    params = load_params()
    trimmed = copy.deepcopy(params)
    trimmed["vehicle"]["B"] = trimmed["vehicle"]["W"]
    run_config(trimmed, "REFERENCE: trimmed, B = W (our assumption)", "")
    print()
    run_config(params, "SENSITIVITY: W/B as printed (Table A.1, B - W = 9 N)", "_buoyant")
    return 0  # always exit 0; the orchestrator decides about failures


def run_config(params, label, suffix):
    print("=== " + label)
    model = RemusModel(params)

    ic = params["initial_conditions"]
    x0 = np.zeros(12)
    x0[0] = float(ic["u"])
    x0[9] = math.radians(float(ic["phi_deg"]))

    os.makedirs(RESULTS_DIR, exist_ok=True)

    all_rows = []
    diameter = None
    for target in params["validation_targets"]:
        case = target["case"]
        segments = parse_schedule(target["input"])
        t_end = segments[-1][1]
        inputs_fn = make_inputs_fn(segments)
        t, X, _F = model.simulate(x0, inputs_fn, t_end)
        all_rows.extend((case,) + row
                        for row in measure_case(case, target, segments, t, X))
        slug = case.replace(" ", "_") + suffix
        plot_case(case, t, X, os.path.join(RESULTS_DIR, slug + ".png"))
        if "rudder" in case:
            diameter = turning_diameter(segments, t, X)

    header = ("case", "quantity", "our value", "published", "within tolerance?")
    print("%-12s | %-28s | %12s | %-28s | %s" % header)
    print("-" * 100)
    for (case, quantity, ours, pub, ok) in all_rows:
        print("%-12s | %-28s | %12.4f | %-28s | %s"
              % (case, quantity, ours, pub, "YES" if ok else "NO"))

    if diameter is not None:
        print()
        print("steady turning diameter, +4 deg rudder case: %.2f m "
              "(report only, no published target)" % diameter)
    print()
    print("figures written to %s" % RESULTS_DIR)


if __name__ == "__main__":
    sys.exit(main())
