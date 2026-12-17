
from pathlib import Path
import numpy as np
import datetime

from spatial_stimuli.entity import load_obj_by_name
from spatial_stimuli.generate import rand_rel
from spatial_stimuli.grid import GridFrame
from spatial_stimuli.relation import Relation

date = datetime.datetime.now()
rng = np.random.default_rng()

rel_word = "to the left of"
first = "apple"
second = "apricot"

first_obj = load_obj_by_name(path="configs/objects.yaml", target_name=first)
second_obj = load_obj_by_name(path="configs/objects.yaml", target_name=second)
rel = Relation(first_obj=first_obj, second_obj=second_obj, rel=rel_word)

my_scene = rel.to_scene(rng)
my_scene.build()
my_scene.render(f"renders/{date.year}_{date.month}_{date.day}_{first}_{rel_word}_{second}.png")
my_scene.save(f"saves/{date.year}_{date.month}_{date.day}_{first}_{rel_word}_{second}.blend")