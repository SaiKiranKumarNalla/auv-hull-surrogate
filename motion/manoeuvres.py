"""Standard manoeuvres for a SixDOFModel: turning circle, zigzag, depth step.

Each manoeuvre returns (t, eta, nu, summary): the time series as numpy arrays
and a dict of summary numbers (turning diameter, overshoot angles, ...).
``plot_manoeuvre`` plots a result with matplotlib (optional ``show``).
"""

import numpy as np

try:
    from .sixdof import rk4_step  # noqa: F401  (re-exported for convenience)
except ImportError:  # running from inside the motion/ directory
    from sixdof import rk4_step  # noqa: F401

_DEFAULT_NU0 = np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0])  # placeholder, not a real vehicle


def _run(model, control, eta0, nu0, t_end, dt):
    """Integrate the model with a temporary control wrench; restores the
    model's original control afterwards."""
    if eta0 is None:
        eta0 = np.zeros(6)
    if nu0 is None:
        nu0 = _DEFAULT_NU0
    old = model.control
    model.control = control
    try:
        return model.simulate(eta0, nu0, t_end, dt)
    finally:
        model.control = old


def turning_circle(model, rudder_or_yaw_moment, t_end, dt=0.01, eta0=None, nu0=None):
    """Turning circle: constant yaw moment (e.g. from a rudder) about body z.

    Returns (t, eta, nu, summary) with the steady yaw rate, steady speed,
    turning diameter D = 2|u|/|r_ss| from the last 20 % of the run, and the
    maximum lateral excursion.
    """
    control = lambda t, eta, nu: np.array([0.0, 0.0, 0.0, 0.0, 0.0, rudder_or_yaw_moment])
    t, eta, nu = _run(model, control, eta0, nu0, t_end, dt)
    n_tail = max(1, len(t) // 5)
    r_ss = float(np.mean(nu[-n_tail:, 5]))
    u_ss = float(np.mean(nu[-n_tail:, 0]))
    summary = {
        "steady_yaw_rate": r_ss,
        "steady_speed": u_ss,
        "turning_diameter": 2.0 * abs(u_ss) / abs(r_ss) if r_ss != 0.0 else np.inf,
        "max_lateral_excursion": float(np.max(np.abs(eta[:, 1]))),
    }
    return t, eta, nu, summary


def zigzag(model, rudder_or_yaw_moment, t_end, switch_angle=10.0, dt=0.01,
           eta0=None, nu0=None):
    """Zigzag (e.g. 10/10): the yaw moment alternates sign each time the
    heading deviates by ``switch_angle`` degrees from the heading at the
    previous switch.

    Returns (t, eta, nu, summary) with the first-overshoot angles in degrees
    (how far the heading continues past each switch angle before reversing).
    """
    if eta0 is None:
        eta0 = np.zeros(6)
    eta0 = np.asarray(eta0, dtype=float)
    switch = np.deg2rad(switch_angle)
    st = {"sign": 1.0, "ref": float(eta0[5]),
          "prev_psi": None, "prev_sign": 1.0, "pend_max": 0.0, "overshoots": []}

    def control(t, eta, nu):
        psi = eta[5]
        if st["prev_psi"] is not None:
            # heading continuing past the previous switch point, old direction
            st["pend_max"] = max(st["pend_max"],
                                 (psi - st["prev_psi"]) * st["prev_sign"])
        if (psi - st["ref"]) * st["sign"] >= switch:
            if st["prev_psi"] is not None:
                st["overshoots"].append(st["pend_max"])
            st["prev_psi"] = psi
            st["prev_sign"] = st["sign"]
            st["pend_max"] = 0.0
            st["sign"] = -st["sign"]
            st["ref"] = psi
        return np.array([0.0, 0.0, 0.0, 0.0, 0.0,
                         st["sign"] * rudder_or_yaw_moment])

    t, eta, nu = _run(model, control, eta0, nu0, t_end, dt)
    if st["prev_psi"] is not None:
        st["overshoots"].append(st["pend_max"])
    overshoot_deg = np.rad2deg(np.array(st["overshoots"]))
    summary = {
        "n_switches": len(overshoot_deg),
        "overshoot_deg": overshoot_deg,
        "mean_overshoot_deg": float(np.mean(overshoot_deg)) if len(overshoot_deg) else np.nan,
        "max_overshoot_deg": float(np.max(overshoot_deg)) if len(overshoot_deg) else np.nan,
    }
    return t, eta, nu, summary


def depth_step(model, pitch_moment, t_end, dt=0.01, eta0=None, nu0=None):
    """Depth step: constant pitch moment (elevator step) about body y.

    Returns (t, eta, nu, summary) with the depth change, the maximum depth
    excursion from the initial depth, and the maximum pitch angle (deg).
    """
    control = lambda t, eta, nu: np.array([0.0, 0.0, 0.0, 0.0, pitch_moment, 0.0])
    t, eta, nu = _run(model, control, eta0, nu0, t_end, dt)
    z0 = eta[0, 2]
    summary = {
        "depth_change": float(eta[-1, 2] - z0),
        "max_depth_excursion": float(np.max(np.abs(eta[:, 2] - z0))),
        "max_pitch_deg": float(np.max(np.abs(np.rad2deg(eta[:, 4])))),
    }
    return t, eta, nu, summary


def plot_manoeuvre(t, eta, nu, summary=None, show=False):
    """Plot a manoeuvre result: trajectory (x-y), depth, heading, body
    velocities.  Returns the matplotlib figure; shows it if ``show``."""
    import matplotlib
    if not show:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    axes[0, 0].plot(eta[:, 0], eta[:, 1])
    axes[0, 0].set_xlabel("x [m]")
    axes[0, 0].set_ylabel("y [m]")
    axes[0, 0].set_title("trajectory")
    axes[0, 0].axis("equal")

    axes[0, 1].plot(t, eta[:, 2])
    axes[0, 1].set_xlabel("t [s]")
    axes[0, 1].set_ylabel("z [m]")
    axes[0, 1].set_title("depth")

    axes[1, 0].plot(t, np.rad2deg(eta[:, 5]))
    axes[1, 0].set_xlabel("t [s]")
    axes[1, 0].set_ylabel("psi [deg]")
    axes[1, 0].set_title("heading")

    axes[1, 1].plot(t, nu[:, 0], label="u")
    axes[1, 1].plot(t, nu[:, 1], label="v")
    axes[1, 1].plot(t, nu[:, 2], label="w")
    axes[1, 1].set_xlabel("t [s]")
    axes[1, 1].set_ylabel("[m/s]")
    axes[1, 1].set_title("body velocities")
    axes[1, 1].legend()

    if summary:
        fig.suptitle(" ".join("%s = %s" % (k, v) for k, v in summary.items()
                              if np.isscalar(v)))
    fig.tight_layout()
    if show:
        plt.show()
    return fig
