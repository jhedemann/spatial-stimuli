
from pathlib import Path
import numpy as np
import datetime

from spatial_stimuli.entity import load_all_objs
from spatial_stimuli.generate import rand_rel

num_trials = 50

rng = np.random.default_rng(19122026)
objs = load_all_objs("configs/objects.yaml")
objs = {name: obj for name, obj in objs.items() if obj.mesh and Path(obj.mesh).exists()}

for i in range(num_trials):
    rel = rand_rel(objs, rng)
    print(rel.to_sentence(lang="en"))
