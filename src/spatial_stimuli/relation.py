"""
Defines the Relation class and useful methods surrounding it.
"""

from pathlib import Path
from typing import Literal, get_args
import numpy as np

from .entity import Object
from .scene import Scene
from .grid import GridFrame, GridSpace

SPATIAL_RELS = Literal[
    "above",
    "below",
    "to the left of",
    "to the right of",
    "in front of",
    "behind",
]

REL_NAMES: tuple[SPATIAL_RELS, ...] = get_args(SPATIAL_RELS)

ALLOWED_RELS = set(REL_NAMES)

OFFSETS: dict[str, tuple[int, int, int]] = {
    "above":           (0, 0, -1),   # second is one below first
    "below":           (0, 0, +1),
    "to the left of":  (0, +1, 0),   # +y is right (from the camera)
    "to the right of": (0, -1, 0),
    "in front of":     (-1, 0, 0),   # +x is towards the camera
    "behind":          (+1, 0, 0),
}

assert set(OFFSETS) == ALLOWED_RELS, "OFFSETS and SPATIAL_RELS must list the same relations"

REL_FR: dict[SPATIAL_RELS, tuple[str, bool]] = {
    "above":           ("au-dessus", True),
    "below":           ("en dessous", True),
    "to the left of":  ("à gauche", True),
    "to the right of": ("à droite", True),
    "in front of":     ("devant", False),
    "behind":          ("derrière", False),
}

assert set(REL_FR) == ALLOWED_RELS, "REL_FR and SPATIAL_RELS must list the same relations"

VOWELS = tuple("aeiouyhàâéèêëîïôûù")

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
            rel: SPATIAL_RELS):

        if rel not in ALLOWED_RELS:
            raise ValueError(
                f"Relation '{rel}' is invalid. Expected one of: {sorted(ALLOWED_RELS)}"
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

    def to_sentence(
            self,
            lang: str = "fr") -> str:

        if lang == "fr":
            a, b = self.first_obj, self.second_obj
            phrase, with_de = REL_FR[self.rel]
            first = article_fr(a.french, a.gender) + a.french
            second = article_fr(b.french, b.gender, with_de) + b.french
            sentence = f"{first[0].upper()}{first[1:]} est {phrase} {second}."
            return sentence.replace("' ", "'") # no space after l'
        elif lang=="en":
            return f"The {self.first_obj.name} is {self.rel} the {self.second_obj.name}."
        else:
            raise ValueError(f"Language {lang!r} not recognized. Use 'en' or 'fr'.")

    def to_space(
            self,
            rng: np.random.Generator,
            shape: tuple[int, int, int] = (3, 3, 3)) -> GridSpace:
        
        space = GridSpace(shape=shape)
        space.set_law_by_string("no_free_float")
        offset = np.array(OFFSETS[self.rel])

        candidates = [
            tuple(int(i) for i in p)
            for p in np.argwhere(space.legal & (space.state == None))
            if space.is_in_bounds(tuple(p + offset))
            and space.legal[tuple(p+offset)]
            and space.state[tuple(p+offset)] is None
        ]

        if not candidates:
            raise ValueError(f"No valid placement for relation {self.rel!r}.")

        first_pos = candidates[rng.integers(len(candidates))]
        second_pos = tuple(int(i) for i in np.array(first_pos) + offset)

        space.add_object(self.first_obj, first_pos)
        space.add_object(self.second_obj, second_pos)

        return space

    def to_scene(
            self,
            rng: np.random.Generator,
            frame: GridFrame | None = None) -> Scene:

        frame = frame or GridFrame()
        return Scene(frame=frame, space=self.to_space(rng, shape=frame.shape))


def article_fr(noun: str, gender: str, with_de: bool = False) -> str:
    if noun.startswith(VOWELS):
        art = "l'"
    else:
        art = "le " if gender == "m" else "la "
    if with_de:
        if art == "le ":
            return "du "
        return "de " + art            # de la / de l'
    return art