"""
HEAVY WIP

Defines methods used for generating trials.
"""

from pathlib import Path
import numpy as np

from .trial import Trial
from .relation import Relation, REL_NAMES
from .entity import Object

def rand_rel(
        objs: dict[str, Object],
        rng: np.random.Generator) -> Relation:

    first_obj = objs[rng.choice(list(objs))]

    blocked_cat = first_obj.cat

    candidates = {name:obj for
                  name, obj in objs.items()
                  if obj.cat != blocked_cat}
    if not candidates:
        raise ValueError(f"No object outside category {blocked_cat!r}.")

    second_obj = candidates[rng.choice(list(candidates))]

    return Relation(
        first_obj=first_obj,
        second_obj=second_obj,
        rel=REL_NAMES[rng.integers(len(REL_NAMES))])

    
