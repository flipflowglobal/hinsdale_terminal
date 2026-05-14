"""
Build all Cython-accelerated modules for JDL.X.
Requires: pip install cython, C compiler (MSVC, GCC, or Clang)

Usage:
    cd core
    python setup.py build_ext --inplace
"""
from setuptools import setup, Extension
from Cython.Build import cythonize
import numpy

cython_directives = {
    "boundscheck": False,
    "wraparound": False,
    "initializedcheck": False,
    "cdivision": True,
    "binding": False,
}

extensions = [
    Extension("bellman_ford_cy", ["bellman_ford_cy.pyx"]),
    Extension("price_feed_cy", ["price_feed_cy.pyx"]),
    Extension("watchdog_kernel_cy", ["watchdog_kernel_cy.pyx"]),
    Extension("wallet_ops_cy", ["wallet_ops_cy.pyx"]),
    Extension("market_data_cy", ["market_data_cy.pyx"]),
    Extension("transaction_cy", ["transaction_cy.pyx"]),
    Extension("shared_mind_cy", ["shared_mind_cy.pyx"]),
]

setup(
    name="jdlx-core-cython",
    ext_modules=cythonize(
        extensions,
        language_level="3",
        compiler_directives=cython_directives,
    ),
    include_dirs=[numpy.get_include()],
    zip_safe=False,
)
