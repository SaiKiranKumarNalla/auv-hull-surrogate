"""6-DOF motion model core for the AUV hull surrogate project.

Implements the task in plan/tasks/D1-sixdof-core.md: a Fossen-style 6-DOF
rigid-body model (NED position + zyx Euler angles, body-frame velocities)
with pluggable hydrodynamics, prolate-spheroid added mass from Lamb's
k-factors, standard manoeuvres, and a self-test in test_motion.py.
"""

from .sixdof import (
    SixDOFModel,
    hydro_from_coefficients,
    skew,
    rotation_matrix,
    transformation_matrix,
    coriolis_rigid_body,
    coriolis_added_mass,
    restoring,
    rk4_step,
)
from .added_mass import prolate_spheroid_added_mass
from .manoeuvres import turning_circle, zigzag, depth_step, plot_manoeuvre

__all__ = [
    "SixDOFModel",
    "hydro_from_coefficients",
    "skew",
    "rotation_matrix",
    "transformation_matrix",
    "coriolis_rigid_body",
    "coriolis_added_mass",
    "restoring",
    "rk4_step",
    "prolate_spheroid_added_mass",
    "turning_circle",
    "zigzag",
    "depth_step",
    "plot_manoeuvre",
]
