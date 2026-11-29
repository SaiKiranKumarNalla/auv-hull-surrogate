"""Self-test for the motion package.  Plain python, no pytest needed.

Run from the repo root:

    python motion/test_motion.py
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from motion.added_mass import prolate_spheroid_added_mass
from motion.sixdof import SixDOFModel, hydro_from_coefficients


def make_model(hydro=None):
    """Neutrally buoyant test vehicle (W = B, G = B at the origin, so g = 0).
    All vehicle numbers are placeholders, not a real vehicle."""
    L = 4.0                          # placeholder, not a real vehicle
    D = 0.5                          # placeholder, not a real vehicle
    rho = 1025.0                     # seawater [kg/m^3]
    mass = 500.0                     # placeholder, not a real vehicle
    inertia = (50.0, 200.0, 200.0)   # placeholder, not a real vehicle
    g0 = 9.81
    M_A = prolate_spheroid_added_mass(L, D, rho)
    return SixDOFModel(mass, inertia, M_A, hydro=hydro,
                       W=mass * g0, B=mass * g0,
                       r_G=(0.0, 0.0, 0.0), r_B=(0.0, 0.0, 0.0))


def test_coast():
    """1. No forces, neutrally buoyant, initial u = 1: straight-line coast."""
    model = make_model()
    nu0 = np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0])  # placeholder, not a real vehicle
    t, eta, nu = model.simulate(np.zeros(6), nu0, t_end=20.0, dt=0.01)
    assert np.allclose(eta[:, 1:], 0.0, atol=1e-9), \
        "y, z and the angles must stay 0 while coasting"
    assert np.allclose(nu, nu0[None, :], atol=1e-12), \
        "velocity must stay constant with no forces"
    assert abs(eta[-1, 0] - 20.0) < 1e-9, "x must grow linearly with u = 1"
    print("PASS 1: coasts in a straight line (x = %.6f m at t = 20 s)"
          % eta[-1, 0])


def test_linear_damping():
    """2. Linear damping only (Xu < 0): u decays exponentially, < 1 % error
    against the analytic solution u(t) = u0 exp(Xu t / M11)."""
    Xu = -0.5  # placeholder, not a real vehicle
    model = make_model(hydro=hydro_from_coefficients({"Xu": Xu}))
    nu0 = np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0])  # placeholder, not a real vehicle
    t, eta, nu = model.simulate(np.zeros(6), nu0, t_end=10.0, dt=0.005)
    M11 = model.M[0, 0]
    u_ana = np.exp(Xu * t / M11)
    err = float(np.max(np.abs(nu[:, 0] - u_ana) / u_ana))
    assert nu[-1, 0] < nu[0, 0], "u must decay for Xu < 0"
    assert err < 0.01, "u must match the analytic exponential within 1 %% (err = %.3e)" % err
    print("PASS 2: linear damping matches analytic solution (max rel err = %.3e)" % err)


def test_energy_conservation():
    """3. D = 0 and tau = 0: kinetic energy 1/2 nu' M nu conserved within
    1e-6 relative over 100 s."""
    model = make_model()
    nu0 = np.array([1.0, 0.3, -0.2, 0.1, 0.05, -0.15])  # placeholder, not a real vehicle
    t, eta, nu = model.simulate(np.zeros(6), nu0, t_end=100.0, dt=0.002)
    E = 0.5 * np.einsum("ni,ij,nj->n", nu, model.M, nu)
    rel = float(np.max(np.abs(E - E[0]) / E[0]))
    assert rel < 1e-6, "kinetic energy must be conserved within 1e-6 (rel drift = %.3e)" % rel
    print("PASS 3: kinetic energy conserved over 100 s (rel drift = %.3e)" % rel)


def test_added_mass_sphere():
    """4. Sphere-like spheroid (L = D): k = 0.5 for all translational axes
    within 1e-3; transverse added inertia vanishes for a sphere."""
    L = 2.0  # placeholder, not a real vehicle
    D = 2.0  # placeholder, not a real vehicle
    rho = 1000.0
    M_A = prolate_spheroid_added_mass(L, D, rho)
    m_displaced = rho * (4.0 / 3.0) * np.pi * (L / 2.0) * (D / 2.0) ** 2
    for i in range(3):
        k = M_A[i, i] / m_displaced
        assert abs(k - 0.5) < 1e-3, \
            "sphere-like spheroid must have k = 0.5 (axis %d: k = %.6f)" % (i, k)
    assert np.allclose(np.diag(M_A)[3:], 0.0, atol=1e-12), \
        "a sphere has no added moment of inertia"
    print("PASS 4: sphere-like spheroid (L = D) gives k = 0.5 on all translational axes")


def main():
    test_coast()
    test_linear_damping()
    test_energy_conservation()
    test_added_mass_sphere()
    print("All motion self-tests passed.")


if __name__ == "__main__":
    main()
