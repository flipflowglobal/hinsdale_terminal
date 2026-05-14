"""20 Advanced Algorithmic Modules — pure numpy/scipy, no I/O."""

from .alg_001_spfa_bellman_ford import SPFABellmanFord
from .alg_002_newton_raphson_amm import NewtonRaphsonAMM
from .alg_003_differential_evolution import DifferentialEvolution
from .alg_004_ppo_agent import PPOAgent
from .alg_005_unscented_kalman_filter import UnscentedKalmanFilter
from .alg_006_thompson_sampling import ThompsonSampling
from .alg_007_cma_es import CMAES
from .alg_008_hmm_viterbi import HMMViterbi
from .alg_009_hawkes_process import HawkesProcess
from .alg_010_kelly_criterion import KellyCriterion
from .alg_011_markowitz_cvar import MarkowitzCVaR
from .alg_012_garch import GARCH
from .alg_013_particle_filter import ParticleFilter
from .alg_014_ou_mle import OUMLE
from .alg_015_black_scholes_pde import BlackScholesPDE
from .alg_016_q_learning import QLearning
from .alg_017_monte_carlo_antithetic import MCAntithetic
from .alg_018_convex_socp import ConvexSOCP
from .alg_019_sage_husa_kalman import SageHusaKalman
from .alg_020_bayesian_structural_ts import BayesianStructuralTS

__all__ = [
    "SPFABellmanFord", "NewtonRaphsonAMM", "DifferentialEvolution",
    "PPOAgent", "UnscentedKalmanFilter", "ThompsonSampling",
    "CMAES", "HMMViterbi", "HawkesProcess", "KellyCriterion",
    "MarkowitzCVaR", "GARCH", "ParticleFilter", "OUMLE",
    "BlackScholesPDE", "QLearning", "MCAntithetic", "ConvexSOCP",
    "SageHusaKalman", "BayesianStructuralTS",
]
