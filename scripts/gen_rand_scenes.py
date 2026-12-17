
from pathlib import Path
import numpy as np
import datetime

from spatial_stimuli.entity import load_all_objs
from spatial_stimuli.generate import rand_rel
from spatial_stimuli.grid import GridFrame

# set config
# num_trials_total = 50

# load all objects into dictionary

# loop over num_trials_total
#   draw random objects from separate categories
#   assemble relation from objects
#   

num_trials = 50

date = datetime.datetime.now()


rng = np.random.default_rng(19122026)
objs = load_all_objs("configs/objects.yaml")
objs = {name: obj for name, obj in objs.items() if obj.mesh and Path(obj.mesh).exists()}


for i in range(num_trials):
    rel = rand_rel(objs, rng)
    print(rel.to_sentence(lang="fr"))

    my_scene = rel.to_scene(rng)
    my_scene.build()
    my_scene.render(f"renders/{date.year}_{date.month}_{date.day}_trial_{i:03d}.png")