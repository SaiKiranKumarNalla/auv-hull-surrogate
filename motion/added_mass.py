"""Added mass of a prolate spheroid from Lamb's k-factors.

Formula source: Lamb, Hydrodynamics, 6th ed. (1932), Art. 104 — the
eccentricity integrals for a prolate spheroid with semi-axes a >= b = c and
eccentricity e = sqrt(1 - b^2/a^2):

    alpha_0 = 2 (1 - e^2) / e^3 * (artanh(e) - e)        (axial)
    beta_0  = 1 / e^2 - (1 - e^2) artanh(e) / e^3         (transverse)
    gamma_0 = 2 - alpha_0 - beta_0   (identity alpha_0 + beta_0 + gamma_0 = 2)

The added masses are m_i = (4/3) pi rho a b^2 * k_i with Lamb's k-factors
k_i = alpha_i / (2 - alpha_i); the sphere limit e -> 0 gives k = 1/2 on all
translational axes.
"""

import numpy as np


def _eccentricity_integrals(e):
    """Lamb's alpha_0, beta_0, gamma_0 for eccentricity e = sqrt(1 - b^2/a^2).

    Uses the series expansion for small e (artanh(e)/e = 1 + e^2/3 + e^4/5 +
    ...) so that the sphere limit e = 0 is exact.
    """
    if e < 1e-3:
        e2 = e * e
        alpha0 = 2.0 / 3.0 - 4.0 / 15.0 * e2
        beta0 = 2.0 / 3.0 + 2.0 / 15.0 * e2
    else:
        at = np.arctanh(e)
        alpha0 = 2.0 * (1.0 - e * e) / e**3 * (at - e)
        beta0 = 1.0 / e**2 - (1.0 - e * e) * at / e**3
    gamma0 = 2.0 - alpha0 - beta0
    return alpha0, beta0, gamma0


def prolate_spheroid_added_mass(L, D, rho):
    """6x6 diagonal added-mass matrix M_A of a prolate spheroid of length L
    and diameter D in a fluid of density rho [kg/m^3].

    Translational entries from Lamb's k-factors (see module docstring).
    Rotational entries (transverse axes) from the ellipsoid formula in terms
    of the eccentricity integrals:
        I_tr = (4/15) pi rho a b^2 (a^2 + b^2)
               * (gamma_0 - alpha_0) / ((2 - alpha_0)(2 - gamma_0))
        # TODO: source  (verify against Lamb, Art. 104)
    The longitudinal entry is zero by symmetry.  For a sphere (L = D) the
    transverse added inertia vanishes, as it must.
    """
    a = L / 2.0
    b = D / 2.0
    if a <= 0.0 or b <= 0.0:
        raise ValueError("L and D must be positive")
    e = np.sqrt(max(0.0, 1.0 - (b / a) ** 2))
    alpha0, beta0, gamma0 = _eccentricity_integrals(e)
    k_axial = alpha0 / (2.0 - alpha0)
    k_transverse = beta0 / (2.0 - beta0)
    m_displaced = rho * (4.0 / 3.0) * np.pi * a * b * b
    I_transverse = ((4.0 / 15.0) * np.pi * rho * a * b * b * (a * a + b * b)
                    * (gamma0 - alpha0) / ((2.0 - alpha0) * (2.0 - gamma0)))
    # TODO: source for the rotational formula above (Lamb, Art. 104)
    return np.diag([k_axial * m_displaced,
                    k_transverse * m_displaced,
                    k_transverse * m_displaced,
                    0.0,
                    I_transverse,
                    I_transverse])
