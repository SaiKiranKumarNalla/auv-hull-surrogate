"""REMUS 100 6-DOF simulation model of Prestero (2001).

Reference: Prestero, "Verification of a Six-Degree of Freedom Simulation
Model for the REMUS AUV", MIT SM thesis, 2001.  All vehicle parameters and
hydrodynamic coefficients are read from ``remus_prestero2001.json`` (next to
this file); nothing is hard-coded here.

Conventions (Prestero Fig. 3-1): body origin at the centre of buoyancy,
x forward, y starboard, z down; NED inertial frame; zyx Euler angles.

State (12-vector):
    x = [u v w p q r x y z phi theta psi]
    (body-frame linear/angular velocities first, then NED position + angles)

Inputs:
    u_in = (delta_s, delta_r)  stern-plane and rudder deflections [rad],
    each saturated at +/- delta_max (vehicle["delta_max_deg"]).

Equations implemented:
    hydrostatics            Eq. 4.3  (weight W at rG, buoyancy B at rB)
    total force/moment      Eq. 4.49 with the rigid-body Coriolis terms
                            moved to the right-hand side (Eq. 6.7)
    mass matrix             Eq. 6.8  (with yg = 0)
    kinematics              Eqs. 3.2 and 3.5 (J1, J2)
    time integration        RK4, Eqs. 6.16-6.18, dt = 1/45 s by default
"""

import json
import math
import os

import numpy as np

try:
    from .sixdof import rotation_matrix, transformation_matrix
except ImportError:  # running from inside the motion/ directory
    from sixdof import rotation_matrix, transformation_matrix

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "remus_prestero2001.json")

DEFAULT_DT = 1.0 / 45.0  # Prestero's integration step [s]


def load_params(path=DATA_FILE):
    """Load the REMUS parameter/coefficient JSON (Prestero 2001, Appendix B)."""
    with open(path, "r") as f:
        return json.load(f)


class RemusModel:
    """Prestero's REMUS force model (Eqs. 4.3, 4.49, 6.7-6.9).

    Parameters are taken from the parsed JSON dict (see ``load_params``):
    ``vehicle`` (W, B, rG, rB, inertias, g, delta_max_deg), ``forces`` and
    ``moments`` (the Appendix B hydrodynamic coefficients).
    """

    def __init__(self, params):
        veh = params["vehicle"]
        self.params = params
        self.g = float(veh["g"])
        self.W = float(veh["W"])
        self.B = float(veh["B"])
        self.rG = np.asarray(veh["rG"], dtype=float)
        self.rB = np.asarray(veh["rB"], dtype=float)
        self.Ixx = float(veh["Ixx"])
        self.Iyy = float(veh["Iyy"])
        self.Izz = float(veh["Izz"])
        self.delta_max = math.radians(float(veh["delta_max_deg"]))
        self.m = self.W / self.g          # m = W/g
        self.xg, self.yg, self.zg = self.rG  # yg = 0 for REMUS
        self.c = dict(params["forces"])
        self.c.update(params["moments"])
        self.M = self._mass_matrix()

    def _mass_matrix(self):
        """Mass matrix M, Eq. 6.8, with yg = 0 (body origin at CB)."""
        m, xg, zg = self.m, self.xg, self.zg
        c = self.c
        return np.array([
            [m - c["Xudot"], 0.0, 0.0, 0.0, m * zg, 0.0],
            [0.0, m - c["Yvdot"], 0.0, -m * zg, 0.0, m * xg - c["Yrdot"]],
            [0.0, 0.0, m - c["Zwdot"], 0.0, -m * xg - c["Zqdot"], 0.0],
            [0.0, -m * zg, 0.0, self.Ixx - c["Kpdot"], 0.0, 0.0],
            [m * zg, 0.0, -m * xg - c["Mwdot"], 0.0, self.Iyy - c["Mqdot"], 0.0],
            [0.0, m * xg - c["Nvdot"], 0.0, 0.0, 0.0, self.Izz - c["Nrdot"]],
        ])

    def _saturate(self, u_in):
        """Saturate the control inputs at +/- delta_max."""
        ds = float(np.clip(float(u_in[0]), -self.delta_max, self.delta_max))
        dr = float(np.clip(float(u_in[1]), -self.delta_max, self.delta_max))
        return ds, dr

    def hydrostatics(self, x):
        """Hydrostatic force/moment, Eq. 4.3: weight W at rG and buoyancy B
        at rB, both vertical in NED, expressed in body axes about the CB.

        Returns the 6-vector (X_HS, Y_HS, Z_HS, K_HS, M_HS, N_HS).
        """
        R = rotation_matrix(x[6:12])
        f_down = R.T @ np.array([0.0, 0.0, 1.0])  # NED "down" in body axes
        F = (self.W - self.B) * f_down
        d = self.W * self.rG - self.B * self.rB
        M_hs = np.cross(d, f_down)
        return np.concatenate([F, M_hs])

    def forces(self, x, u_in):
        """Total external force/moment on the vehicle, Eq. 4.49.

        The rigid-body Coriolis/centripetal terms are already on the
        right-hand side (Eq. 6.7), so this 6-vector is what multiplies
        M^-1 in Eq. 6.9.  ``u_in = (delta_s, delta_r)`` in rad (saturated).
        """
        c = self.c
        m, xg, yg, zg = self.m, self.xg, 0.0, self.zg  # yg = 0
        u, v, w, p, q, r = x[0:6]
        ds, dr = self._saturate(u_in)
        hs = self.hydrostatics(x)
        X = (hs[0] + c["Xuu"] * u * abs(u)
             + (c["Xwq"] - m) * w * q + (c["Xqq"] + m * xg) * q ** 2
             + (c["Xvr"] + m) * v * r + (c["Xrr"] + m * xg) * r ** 2
             - m * yg * p * q - m * zg * p * r + c["Xprop"])
        Y = (hs[1] + c["Yvv"] * v * abs(v) + c["Yrr"] * r * abs(r)
             + c["Yuv"] * u * v + (c["Ywp"] + m) * w * p
             + (c["Yur"] - m) * u * r - m * zg * q * r
             + (c["Ypq"] - m * xg) * p * q + c["Yuudr"] * u ** 2 * dr)
        Z = (hs[2] + c["Zww"] * w * abs(w) + c["Zqq"] * q * abs(q)
             + c["Zuw"] * u * w + (c["Zuq"] + m) * u * q
             + (c["Zvp"] - m) * v * p + m * zg * p ** 2 + m * zg * q ** 2
             + (c["Zrp"] - m * xg) * r * p + c["Zuuds"] * u ** 2 * ds)
        K = (hs[3] + c["Kpp"] * p * abs(p) - (self.Izz - self.Iyy) * q * r
             - m * zg * w * p + m * zg * u * r + c["Kprop"])
        Mo = (hs[4] + c["Mww"] * w * abs(w) + c["Mqq"] * q * abs(q)
              + (c["Mrp"] - (self.Ixx - self.Izz)) * r * p + m * zg * v * r
              - m * zg * w * q + (c["Muq"] - m * xg) * u * q
              + c["Muw"] * u * w + (c["Mvp"] + m * xg) * v * p
              + c["Muuds"] * u ** 2 * ds)
        N = (hs[5] + c["Nvv"] * v * abs(v) + c["Nrr"] * r * abs(r)
             + c["Nuv"] * u * v + (c["Npq"] - (self.Iyy - self.Ixx)) * p * q
             + (c["Nwp"] - m * xg) * w * p + (c["Nur"] + m * xg) * u * r
             + c["Nuudr"] * u ** 2 * dr)
        return np.array([X, Y, Z, K, Mo, N])

    def derivative(self, x, u_in):
        """Time derivative of the state, Eqs. 6.7-6.9 + 3.2/3.5.

        Returns ``(xdot, forces)`` with
            nu_dot  = M^-1 F        (Eq. 6.9, F from Eq. 4.49)
            eta_dot = J(eta) nu     (Eqs. 3.2 and 3.5: J = diag(J1, J2))
            xdot    = [nu_dot; eta_dot]
        and ``forces`` the 6-vector F of Eq. 4.49 at this state.
        """
        x = np.asarray(x, dtype=float)
        F = self.forces(x, u_in)
        nu_dot = np.linalg.solve(self.M, F)
        eta_dot = transformation_matrix(x[6:12]) @ x[0:6]
        return np.concatenate([nu_dot, eta_dot]), F

    def simulate(self, x0, inputs_fn, t_end, dt=DEFAULT_DT):
        """Fixed-step RK4 integration (Eqs. 6.16-6.18).

        ``inputs_fn(t) -> (delta_s, delta_r)`` in rad.  Returns
        ``(t, X, F)`` with ``t`` shape (n,), ``X`` the state history (n, 12)
        and ``F`` the Eq. 4.49 force history (n, 6).
        """
        x = np.asarray(x0, dtype=float)
        n = int(round(t_end / dt)) + 1
        t = np.arange(n) * dt
        X = np.empty((n, 12))
        F = np.empty((n, 6))
        for i in range(n):
            xdot, F[i] = self.derivative(x, inputs_fn(t[i]))
            X[i] = x
            if i < n - 1:
                k1 = xdot
                k2 = self.derivative(x + 0.5 * dt * k1,
                                     inputs_fn(t[i] + 0.5 * dt))[0]
                k3 = self.derivative(x + 0.5 * dt * k2,
                                     inputs_fn(t[i] + 0.5 * dt))[0]
                k4 = self.derivative(x + dt * k3,
                                     inputs_fn(t[i] + dt))[0]
                x = x + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        return t, X, F


_default_model = RemusModel(load_params())


def derivative(x, u_in):
    """``derivative(x, u_in) -> (xdot, forces)`` on the default REMUS model
    loaded from ``remus_prestero2001.json`` next to this file."""
    return _default_model.derivative(x, u_in)


def simulate(x0, inputs_fn, t_end, dt=DEFAULT_DT):
    """``simulate(x0, inputs_fn, t_end, dt)`` on the default REMUS model;
    dt defaults to 1/45 s (Prestero's step)."""
    return _default_model.simulate(x0, inputs_fn, t_end, dt=dt)
