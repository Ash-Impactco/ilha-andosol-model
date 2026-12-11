"""RockCheck: an open feedstock checker and weathering simulator for enhanced rock weathering.

Every result in this package is a screening result. Nothing here is a
verified carbon removal.
"""

__version__ = "0.1.0"

from . import co2_potential, minerals, norm, pte, reactivity, sampling, traceability  # noqa: F401
from .data import load_feedstocks, get_feedstock  # noqa: F401
