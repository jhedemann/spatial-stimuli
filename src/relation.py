"""
Defines the Relation class and useful methods surrounding it.
"""

from pathlib import Path
from entity import Object
from scene import Scene
from grid import GridFrame, GridSpace
from typing import Literal, get_args
import numpy as np

spatial_rels = Literal[
    "above",
    "below",
    "to the left of",
    "to the right of",
    "in front of",
    "behind",
]

allowed_rels = set(get_args(spatial_rels))

class Relation:
    """
    Represents a spatial relation between two objects.
    Used for sentences and visual scenes alike.

    Attributes:
        first_obj = First object (e.g. "apple" Object)
        second_obj = Second object (e.g. "hat" Object)
        rel = Relational word determining the relation (e.g. "above")
    """

    def __init__(
            self,
            first_obj: Object,
            second_obj: Object,
            rel: allowed_rels):

        if rel not in allowed_rels:
            raise ValueError(
                f"Relation '{rel}' is invalid. Expected one of: {sorted(allowed_rels)}"
                )
        else:
            self.rel = rel

        self.first_obj = first_obj
        self.second_obj = second_obj

        match rel:
            case "above":
                self.first_obj.role = "higher"
                self.second_obj.role = "lower"
            case "below":
                self.first_obj.role = "lower"
                self.second_obj.role = "higher"
            case "to the left of":
                self.first_obj.role = "left"
                self.second_obj.role = "right"
            case "to the right of":
                self.first_obj.role = "right"
                self.second_obj.role = "left"
            case "in front of":
                self.first_obj.role = "front"
                self.second_obj.role = "hind"
            case "behind":
                self.first_obj.role = "hind"
                self.second_obj.role = "front"

    def to_sentence(self) -> str:
        return f"The {self.first_obj.name} is {self.rel} the {self.second_obj.name}."

    def to_scene(
            self,
            rng: np.random.Generator) -> Scene:

        scene = Scene(frame=GridFrame(), space=GridSpace())

        # generate random spatial configuration of given relation
        match self.rel:
            case "above":
                # create new legal array -> for above to work, first_obj needs to have a z-value > 0
                scene.space.set_law_by_string("no_free_float")
                scene.space.add_law(law="legal_for_above")
                # generate random legal position to put first_obj into
                first_pos = scene.space.get_rand_pos(rng)
                scene.space.add_object(self.first_obj, first_pos)
                # put second_obj at z-1 of first_obj
                second_pos = first_pos[2] - 1 # index 2 = dimension z
                scene.space.add_object(self.second_obj, second_pos) 
            case "below":
                scene.space.set_law_by_string("no_free_float")
                scene.space.add_law(law="legal_for_below")

                first_pos = scene.space.get_rand_pos(rng)
                scene.space.add_object(self.first_obj, first_pos)

                second_pos = first_pos[2] + 1 # index 2 = dimension z
                scene.space.add_object(self.second_obj, second_pos) 
            case "to the left of":
                scene.space.set_law_by_string("no_free_float")
                scene.space.add_law(law="legal_for_left")

                first_pos = scene.space.get_rand_pos(rng)
                scene.space.add_object(self.first_obj, first_pos)

                second_pos = first_pos[1] + 1 # index 1 = dimension y
                scene.space.add_object(self.second_obj, second_pos) 
            case "to the right of":
                scene.space.set_law_by_string("no_free_float")
                scene.space.add_law(law="legal_for_left")

                first_pos = scene.space.get_rand_pos(rng)
                scene.space.add_object(self.first_obj, first_pos)

                second_pos = first_pos[1] + 1 # index 1 = dimension y
                scene.space.add_object(self.second_obj, second_pos) 
            case "in front of":
                scene.space.set_law_by_string("no_free_float")
                scene.space.add_law(law="legal_for_front")

                first_pos = scene.space.get_rand_pos(rng)
                scene.space.add_object(self.first_obj, first_pos)

                second_pos = first_pos[0] - 1 # index 0 = dimension x
                scene.space.add_object(self.second_obj, second_pos) 
            case "behind":
                scene.space.set_law_by_string("no_free_float")
                scene.space.add_law(law="legal_for_behind")

                first_pos = scene.space.get_rand_pos(rng)
                scene.space.add_object(self.first_obj, first_pos)

                second_pos = first_pos[0] + 1 # index 0 = dimension x
                scene.space.add_object(self.second_obj, second_pos) 

        return scene
    