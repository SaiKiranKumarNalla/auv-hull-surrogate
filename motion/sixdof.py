"""6-DOF rigid-body motion model of a marine craft.

Reference: Fossen, Handbook of Marine Craft Hydrodynamics and Motion Control,
2nd ed., 2021, ch. 2-8.

State:
    eta = (x, y, z, phi, theta, psi)  position in NED + Euler angles (zyx)
    nu  = (u, v, w, p, q, r)          linear/angular velocity in body axes

Equations of motion:
    M nu' + C(nu) nu + D(nu) nu + g(eta) = tau
    eta' = J(eta) nu
with M = M_RB + M_A and C = C_RB + C_A built from M with the standard
skew-symmetric formulas of the Handbook.

Hydrodynamic forces other than added mass (i.e. the -D(nu) nu term) come from
a pluggable function ``hydro(nu) -> 6-vector`` (body axes, about the origin of
the body frame).  This is where the CFD surrogate will plug in later;
``hydro_from_coefficients`` provides a simple linear+quadratic model.

tau is the propeller thrust along body x (input function of time) plus an
optional control wrench (e.g. fin forces).

Integrator: fixed-step RK4 with user-given step dt.
"""

import numpy as np


def skew(v):
    """Skew-symmetric matrix S(v) such that S(v) a = v x a."""
    v = np.asarray(v, dtype=float)
    return np.array([[0.0, -v[2], v[1]],
                     [v[2], 0.0, -v[0]],
                     [-v[1], v[0], 0.0]])


def rotation_matrix(eta):
    """R(eta): body -> NED rotation matrix for zyx Euler angles (roll phi,
    pitch theta, yaw psi)."""
    phi, theta, psi = eta[3], eta[4], eta[5]
    Rx = np.array([[1.0, 0.0, 0.0],
                   [0.0, np.cos(phi), -np.sin(phi)],
                   [0.0, np.sin(phi), np.cos(phi)]])
    Ry = np.array([[np.cos(theta), 0.0, np.sin(theta)],
                   [0.0, 1.0, 0.0],
                   [-np.sin(theta), 0.0, np.cos(theta)]])
    Rz = np.array([[np.cos(psi), -np.sin(psi), 0.0],
                   [np.sin(psi), np.cos(psi), 0.0],
                   [0.0, 0.0, 1.0]])
    return Rz @ Ry @ Rx


def transformation_matrix(eta):
    """J(eta) = diag(R(eta), T(eta)) mapping body velocity nu to eta_dot for
    zyx Euler angles (Handbook ch. 2)."""
    phi, theta = eta[3], eta[4]
    c, s = np.cos(theta), np.sin(theta)
    T = np.array([[1.0, np.sin(phi) * np.tan(theta), np.cos(phi) * np.tan(theta)],
                  [0.0, np.cos(phi), -np.sin(phi)],
                  [0.0, np.sin(phi) / c, np.cos(phi) / c]])
    J = np.zeros((6, 6))
    J[:3, :3] = rotation_matrix(eta)
    J[3:, 3:] = T
    return J


def coriolis_rigid_body(nu, mass, inertia):
    """C_RB(nu) for M_RB = diag(m, m, m, Ix, Iy, Iz) (body axes, centre of mass
    at the body origin), Handbook ch. 2.  Satisfies nu' C_RB nu = 0 and
    C_RB nu = [m w x v; w x (I w)]."""
    m = float(mass)
    Ix, Iy, Iz = np.asarray(inertia, dtype=float)
    u, v, w, p, q, r = nu
    C = np.zeros((6, 6))
    C[:3, 3:] = -m * skew(nu[:3])
    C[3:, :3] = m * skew(nu[:3])
    C[3:, 3:] = -skew(np.array([Ix * p, Iy * q, Iz * r]))
    return C


def coriolis_added_mass(nu, M_A):
    """C_A(nu) for a diagonal added-mass matrix M_A = diag(a11..a66)
    (Handbook ch. 2/7, Kirchhoff form).  Satisfies nu' C_A nu = 0.
    Off-diagonal added-mass terms are neglected."""
    a11, a22, a33, a44, a55, a66 = np.diag(M_A)
    u, v, w, p, q, r = nu
    return np.array([
        [0.0, 0.0, 0.0, 0.0, -a33 * w, a22 * v],
        [0.0, 0.0, 0.0, a33 * w, 0.0, -a11 * u],
        [0.0, 0.0, 0.0, -a22 * v, a11 * u, 0.0],
        [0.0, -a33 * w, a22 * v, 0.0, -a66 * r, a55 * q],
        [a33 * w, 0.0, -a11 * u, a66 * r, 0.0, -a44 * p],
        [-a22 * v, a11 * u, 0.0, -a55 * q, a44 * p, 0.0],
    ])


def restoring(eta, W, B, r_G, r_B):
    """g(eta): restoring force/moment from weight W at r_G and buoyancy B at
    r_B, both vertical in NED (Handbook ch. 2/4 restoring-force formula).

    Returns the LHS term of M nu' + C nu + D nu + g(eta) = tau, i.e. the
    negative of the weight/buoyancy wrench expressed in body axes:
        F = (W - B) R' e_z,  M = (W r_G - B r_B) x (R' e_z),  g = -(F, M).
    """
    R = rotation_matrix(eta)
    f = R.T @ np.array([0.0, 0.0, 1.0])  # NED "down" direction in body axes
    F = (W - B) * f
    d = W * np.asarray(r_G, dtype=float) - B * np.asarray(r_B, dtype=float)
    M = np.cross(d, f)
    return -np.concatenate([F, M])


def hydro_from_coefficients(coeffs):
    """Build a ``hydro(nu) -> 6-vector`` from named hydrodynamic coefficients.

    All coefficients default to 0.0 and must be supplied by the user, e.g.
    ``hydro_from_coefficients({'Xu': -0.5, 'Xuu': -1.2, 'Nv': ..., ...})``.
    Linear + quadratic terms, body axes, about the body origin:
        X = Xu*u + Xuu*u*|u|
        Y = Yv*v + Yvv*v*|v| + Yr*r
        Z = Zw*w + Zww*w*|w| + Zq*q
        K = Kp*p + Kpp*p*|p|
        M = Mw*w + Mww*w*|w| + Mq*q
        N = Nv*v + Nvv*v*|v| + Nr*r + Nrr*r*|r|
    Coefficients are force per unit velocity, so a damping derivative is
    negative (e.g. Xu < 0 decelerates).
    """
    c = {k: float(v) for k, v in coeffs.items()}

    def hydro(nu):
        u, v, w, p, q, r = nu
        g = c.get
        return np.array([
            g('Xu', 0.0) * u + g('Xuu', 0.0) * u * abs(u),
            g('Yv', 0.0) * v + g('Yvv', 0.0) * v * abs(v) + g('Yr', 0.0) * r,
            g('Zw', 0.0) * w + g('Zww', 0.0) * w * abs(w) + g('Zq', 0.0) * q,
            g('Kp', 0.0) * p + g('Kpp', 0.0) * p * abs(p),
            g('Mw', 0.0) * w + g('Mww', 0.0) * w * abs(w) + g('Mq', 0.0) * q,
            g('Nv', 0.0) * v + g('Nvv', 0.0) * v * abs(v)
            + g('Nr', 0.0) * r + g('Nrr', 0.0) * r * abs(r),
        ])

    return hydro


def rk4_step(f, t, y, dt):
    """One fixed-step RK4 step of y' = f(t, y)."""
    k1 = f(t, y)
    k2 = f(t + 0.5 * dt, y + 0.5 * dt * k1)
    k3 = f(t + 0.5 * dt, y + 0.5 * dt * k2)
    k4 = f(t + dt, y + dt * k3)
    return y + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)


class SixDOFModel:
    """6-DOF model: M nu' + C(nu) nu + g(eta) = tau + hydro(nu), eta' = J nu.

    Parameters
    ----------
    mass : float           mass m [kg]
    inertia : (Ix, Iy, Iz) diagonal rigid-body inertia, body axes [kg m^2]
    M_A : (6, 6) ndarray   added-mass matrix (see added_mass.py)
    hydro : callable       nu -> 6-vector of hydrodynamic forces other than
                           added mass (body axes); default: zero
    W, B : float           weight and buoyancy [N]
    r_G, r_B : (3,)        positions of G and B in body axes [m]
    thrust : callable      t -> propeller thrust along body x [N]; default 0
    control : callable     (t, eta, nu) -> 6-vector control wrench (fin
                           forces etc.); default: zero
    """

    def __init__(self, mass, inertia, M_A, hydro=None, W=0.0, B=0.0,
                 r_G=(0.0, 0.0, 0.0), r_B=(0.0, 0.0, 0.0), thrust=None,
                 control=None):
        self.mass = float(mass)
        self.inertia = np.asarray(inertia, dtype=float)
        self.M_A = np.asarray(M_A, dtype=float)
        self.M_RB = np.diag([self.mass, self.mass, self.mass,
                             self.inertia[0], self.inertia[1], self.inertia[2]])
        self.M = self.M_RB + self.M_A
        self.hydro = hydro if hydro is not None else (lambda nu: np.zeros(6))
        self.W = float(W)
        self.B = float(B)
        self.r_G = np.asarray(r_G, dtype=float)
        self.r_B = np.asarray(r_B, dtype=float)
        self.thrust = thrust if thrust is not None else (lambda t: 0.0)
        self.control = (control if control is not None
                        else (lambda t, eta, nu: np.zeros(6)))

    def C(self, nu):
        """C(nu) = C_RB(nu) + C_A(nu)."""
        return (coriolis_rigid_body(nu, self.mass, self.inertia)
                + coriolis_added_mass(nu, self.M_A))

    def g(self, eta):
        """Restoring force/moment g(eta) from weight and buoyancy."""
        return restoring(eta, self.W, self.B, self.r_G, self.r_B)

    def tau(self, t, eta, nu):
        """Propeller thrust along x plus the control wrench."""
        return (np.array([self.thrust(t), 0.0, 0.0, 0.0, 0.0, 0.0])
                + self.control(t, eta, nu))

    def rhs(self, t, state):
        """Time derivative of the 12-vector state = (eta, nu)."""
        eta = state[:6]
        nu = state[6:]
        nu_dot = np.linalg.solve(
            self.M,
            self.tau(t, eta, nu) + self.hydro(nu) - self.C(nu) @ nu - self.g(eta),
        )
        eta_dot = transformation_matrix(eta) @ nu
        return np.concatenate([eta_dot, nu_dot])

    def simulate(self, eta0, nu0, t_end, dt):
        """Fixed-step RK4 integration.  Returns (t, eta_hist, nu_hist) with
        eta_hist / nu_hist of shape (n_steps, 6)."""
        eta0 = np.asarray(eta0, dtype=float)
        nu0 = np.asarray(nu0, dtype=float)
        n = int(round(t_end / dt)) + 1
        t = np.arange(n) * dt
        state = np.concatenate([eta0, nu0])
        Y = np.empty((n, 12))
        for i in range(n):
            Y[i] = state
            if i < n - 1:
                state = rk4_step(self.rhs, t[i], state, dt)
        return t, Y[:, :6], Y[:, 6:]
