"""
Defines classes needed for the grid as well as useful methods surrounding it.
"""


from dataclasses import dataclass, field, replace
from collections import Counter
from pathlib import Path
import numpy as np
from numpy.typing import ArrayLike, NDArray

import bpy
import bmesh

from .entity import Object

LIGHTS = {
    "main-light":   ((10.524, 9.384, 3.979), (1.2872, 0.2469, 2.2259),   650.0, 2.125),
    "side-light":   ((13.141, 1.510, 1.457), (0.0273, 1.6182, -0.0273),   25.0, 3.051),
    "edge-light-1": ((0.05, 3.0, 3.0),       (0.0, -np.pi / 2, 0.0),      15.0, 3.0),
    "edge-light-2": ((3.0, 0.05, 3.0),       (np.pi / 2, 0.0, 0.0),       15.0, 3.0),
    "edge-light-3": ((3.0, 3.0, 0.05),       (np.pi, 0.0, 0.0),           15.0, 3.0),
}

@dataclass
class GridFrame:
    """
    Represents the physical grid seen in the rendered Blender scene.
    """

    origin: tuple[float, float, float] = (0.0, 0.0, 0.0)
    shape: tuple[int, int, int] = (3, 3, 3)
    cell_size: float = 1.5
    beam_thickness: float = 0.10
    wall_thickness: float = 0.025
    panel_thickness: float = 0.05
    root_name: str = "GridFrameRoot"
    wall_color: tuple[float, float, float, float] = (0.065, 0.065, 0.065, 1.0)
    beam_color: tuple[float, float, float, float] = (0.117, 0.117, 0.117, 1.0)
    panel_color: tuple[float, float, float, float] = (0.8, 0.8, 0.8, 1.0)
    walls: list[bpy.types.Object] = field(default_factory=list, init=False)
    beams: list[bpy.types.Object] = field(default_factory=list, init=False)
    root: bpy.types.Object | None = field(default=None, init=False)

    def build(self, collection: bpy.types.Collection | None = None) -> None:
        """Builds a 3D grid wireframe in Blender."""

        # clear grid if already existing
        self.clear()

        bt = self.beam_thickness
        wt = self.wall_thickness

        # create root object and link to collection
        target_col = collection or bpy.context.scene.collection
        root_obj = bpy.data.objects.new(self.root_name, None)
        root_obj.location = self.origin
        target_col.objects.link(root_obj)
        self.root = root_obj

        # remove default cube
        cube = bpy.data.objects.get("Cube")
        if cube is not None:
            bpy.data.objects.remove(cube, do_unlink=True)

        ## build walls
        walls = []
        wall_size = max(self.shape) * self.cell_size * 10

        back_mesh = create_box_mesh(name="wback", size=(wt, wall_size, wall_size))
        back_wall = make_obj_from_mesh(back_mesh)
        back_wall.location = (-(bt+wt)/2, 0.0, 0.0)
        walls.append(back_wall)

        bot_mesh = create_box_mesh(name="wbot", size=(wall_size, wall_size, wt))
        bot_wall = make_obj_from_mesh(bot_mesh)
        bot_wall.location = (0.0, 0.0, -(bt+wt)/2)
        walls.append(bot_wall)

        wall_mat = get_material("GridWall", self.wall_color)
        for wall in walls:
            wall.data.materials.append(wall_mat)
            wall.parent = root_obj
            target_col.objects.link(wall)
        self.walls = walls

        ## build beams
        hx, hy, hz = np.asarray(self.shape) * self.cell_size

        # build origin beams first
        beams = []

        m_origx = create_box_mesh(name="origx", size=(hx+bt, bt, bt))
        b_origx = make_obj_from_mesh(m_origx)
        b_origx.location = (hx/2.0, 0.0, 0.0)
        beams.append(b_origx)

        m_origy = create_box_mesh(name="origy", size=(bt, hy+bt, bt))
        b_origy = make_obj_from_mesh(m_origy)
        b_origy.location = (0.0, hy/2.0, 0.0)
        beams.append(b_origy)

        m_origz = create_box_mesh(name="origz", size=(bt, bt, hz+bt))
        b_origz = make_obj_from_mesh(m_origz)
        b_origz.location = (0.0, 0.0, hz/2.0)
        beams.append(b_origz)

        # build other beams per orientation
        nx, ny, nz = self.shape

        for i in range(1, nx+1):
            this_mesh = create_box_mesh(name=f"beam{i}onxdiry", size=(bt, hy+bt, bt))
            this_beam = make_obj_from_mesh(this_mesh)
            this_beam.location = (self.cell_size*i, hy/2, 0.0)
            beams.append(this_beam)

            this_mesh = create_box_mesh(name=f"beam{i}onxdirz", size=(bt, bt, hz+bt))
            this_beam = make_obj_from_mesh(this_mesh)
            this_beam.location = (self.cell_size*i, 0.0, hz/2)
            beams.append(this_beam)

        for i in range(1, ny+1):
            this_mesh = create_box_mesh(name=f"beam{i}onydirx", size=(hx+bt, bt, bt))
            this_beam = make_obj_from_mesh(this_mesh)
            this_beam.location = (hx/2, self.cell_size*i, 0.0)
            beams.append(this_beam)

            this_mesh = create_box_mesh(name=f"beam{i}onydirz", size=(bt, bt, hz+bt))
            this_beam = make_obj_from_mesh(this_mesh)
            this_beam.location = (0.0, self.cell_size*i, hz/2)
            beams.append(this_beam)

        for i in range(1, nz+1):
            this_mesh = create_box_mesh(name=f"beam{i}onzdirx", size=(hx+bt, bt, bt))
            this_beam = make_obj_from_mesh(this_mesh)
            this_beam.location = (hx/2, 0.0, self.cell_size*i)
            beams.append(this_beam)

            this_mesh = create_box_mesh(name=f"beam{i}onzdiry", size=(bt, hy+bt, bt))
            this_beam = make_obj_from_mesh(this_mesh)
            this_beam.location = (0.0, hy/2, self.cell_size*i)          
            beams.append(this_beam)

        beam_mat = get_material("GridBeam", self.beam_color)
        for beam in beams:
            beam.data.materials.append(beam_mat)
            beam.parent = root_obj
            target_col.objects.link(beam)
        self.beams = beams

        # bpy.ops.wm.save_as_mainfile(filepath=str(Path("grid_test_new.blend").resolve()))

        return

    def clear(self) -> None:
        """Remove every grid with this root name, including everything parented to it."""
        roots = [o for o in bpy.data.objects
                if o.name == self.root_name or o.name.startswith(f"{self.root_name}.")]

        for root in roots:
            for child in list(root.children_recursive):
                bpy.data.objects.remove(child, do_unlink=True)
            bpy.data.objects.remove(root, do_unlink=True)

        self.walls = []
        self.beams = []
        self.root = None

    def get_cell_center(
            self,
            pos: tuple[int, int, int]) -> tuple[float, float, float]:

        center = np.asarray(self.origin) + (np.asarray(pos) + 0.5) * self.cell_size

        return tuple(float(c) for c in center)

    def add_panel(self, pos: tuple[int, int, int], axis: int) -> None:
        """Add a panel at pos, projected along axis (0=x, 1=y, 2=z) onto the plane where axis is 0."""
        size = [self.cell_size] * 3
        size[axis] = self.panel_thickness

        location = [(p + 0.5) * self.cell_size for p in pos]
        location[axis] = 0.0

        panel = make_obj_from_mesh(create_box_mesh(name=f"panel_{'xyz'[axis]}", size=tuple(size)))
        panel.data.materials.append(get_material("GridPanel", self.panel_color))
        panel.location = location
        panel.parent = self.root
        bpy.context.scene.collection.objects.link(panel)

def create_box_mesh(
        name: str,
        size: tuple[float, float, float]) -> bpy.types.Mesh:
    """Create a mesh object for a box (e.g. beam or panel) of a given size."""
    sx, sy, sz = size

    box = bmesh.new()
    bmesh.ops.create_cube(box, size=1.0)
    bmesh.ops.scale(box, vec=(sx, sy, sz), verts=box.verts)

    mesh = bpy.data.meshes.new(name)
    box.to_mesh(mesh)
    box.free()

    return mesh

def get_material(
        name: str,
        color: tuple[float, float, float, float],
        roughness: float = 0.5) -> bpy.types.Material:
    
    """Get the material with this name, or create it, and set its look."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color    # RGBA, each 0-1
    bsdf.inputs["Roughness"].default_value = roughness

    return mat

def make_obj_from_mesh(mesh: bpy.types.Mesh) -> bpy.types.Object:
    """Turn a mesh into a Blender object."""

    obj = bpy.data.objects.new(mesh.name, mesh)
    return obj

import bpy


def ensure_default_camera(
    name: str = "Camera",
    location: tuple[float, float, float] = (16.82, 7.24, 3.73),
    rotation_euler: tuple[float, float, float] = (1.45, 0.0, 1.91),
    rotation_mode: str = "XYZ",
    lens: float = 50.0,
    sensor_width: float = 36.0,
    sensor_fit: str = "AUTO",
) -> bpy.types.Object:
    """Sets the camera back to settings visually determined as optimal."""

    cam_obj = bpy.data.objects.get(name)

    cam_obj.rotation_mode = rotation_mode
    cam_obj.location = location
    cam_obj.rotation_euler = rotation_euler

    cam_obj.data.lens = lens
    cam_obj.data.sensor_width = sensor_width
    cam_obj.data.sensor_fit = sensor_fit

    bpy.context.scene.camera = cam_obj

    return cam_obj

def ensure_default_lights() -> None:
    """Sets up the lights determined visually in Blender."""

    # remove Blender's default light
    default = bpy.data.objects.get("Light")
    if default is not None:
        bpy.data.objects.remove(default, do_unlink=True)

    for name, (location, rotation, energy, size) in LIGHTS.items():
        obj = bpy.data.objects.get(name)
        if obj is None:
            obj = bpy.data.objects.new(name, bpy.data.lights.new(name, type="AREA"))
            bpy.context.scene.collection.objects.link(obj)

        obj.location = location
        obj.rotation_euler = rotation
        obj.data.energy = energy
        obj.data.shape = "SQUARE"
        obj.data.size = size

def ensure_default_world(
        strength: float = 1.0,
        color: tuple[float, float, float, float] = (0.0802, 0.0802, 0.0802, 1.0)) -> None:
    """Sets the background light."""

    bg = bpy.context.scene.world.node_tree.nodes["Background"]
    bg.inputs["Strength"].default_value = strength
    bg.inputs["Color"].default_value = color     

class GridSpace:
    """
    Represents the slots in the grid in all three dimensions.
    
    Attributes:
        shape = Tuple that specifies the grid shape
        state = Numpy array filled with Object objects
        legal = Binary numpy array that specifies where Object objects are allowed
        _next_id = Integer id being passed onto added objects and iteratively increased
    """

    def __init__(
        self,
        shape: tuple[int, int, int] = (3, 3, 3)):

        self.shape = shape
        # attribute state should be an array of shape self.shape and each entry should contain an object of type Object 
        self.state = np.full(self.shape, None, dtype=object) # cells: Object | None
        # attribute legal = binary array of shape Gridspace.shape that defines where objects are allowed to be
        self.legal = np.ones(shape=self.shape)
        # attribute _next_id = integer id being passed onto added objects and iteratively increased
        self._next_id = 0

    # method count_objects = returns list ob objects and their amount in the grid 
    def count_objects_by_obj(self) -> Counter:
        return Counter(obj.name for obj in self.state.flat if obj is not None)

    def count_objects_total(self) -> np.int64:
        return np.size(self.state[self.state != None].flat)
    
    # method get_position = takes Object object and returns its position in the grid
    def get_position(
            self,
            obj: Object) -> tuple[int, int, int]:
        
        matches = np.argwhere(self.state == obj)
        if len(matches) == 0:
            raise KeyError(f"{obj} is not in the grid")
        return tuple(int(i) for i in matches[0])

    # method get_object = takes position tuple and returns the corresponding object
    def get_object(
            self,
            pos: tuple[int, int, int]) -> Object:

        if not self.is_legal(pos):
                raise ValueError(f"Position {pos} is not legal.")

        if self.is_free(pos):
            raise ValueError(f"Position {pos} is not occupied yet.")

        return self.state[pos]     

    # method set_law_by_array = takes array of legal slots and fills attribute legal accordingly
    def set_law_by_array(
            self,
            law: ArrayLike) -> None:

        law = np.asarray(law, dtype=bool)
        if law.shape != self.shape:
            raise ValueError(f"Law has shape {law.shape}, expected {self.shape}.")
        self.legal = law

    def _get_law_from_string(
            self,
            law: str) -> NDArray[np.bool_]:

        x, y, z = np.indices(self.shape)

        match law:
            case "no_free_float":
                return (x == 0) | (y == 0) | (z == 0) 
            case "no_back_corner":
                return ~((x == 0) & (y == 0))
            case "legal_for_above":
                return z > 0
            case "legal_for_below":
                return z < self.shape[2] - 1
            case "legal_for_left":
                return y < self.shape[1] - 1
            case "legal_for_right":
                return y > 0
            case "legal_for_front":
                return x > 0
            case "legal_for_behind":
                return x < self.shape[0] - 1
            case _:
                raise ValueError(f"Law {law!r} not recognized.")

    # method set_law_by_string = takes rule as string and fills attribute legal accordingly
    def set_law_by_string(
            self,
            law: str = "no_free_float") -> None:

        self.legal = self._get_law_from_string(law)

    def add_law(
            self,
            law: ArrayLike | str) -> None:

        if isinstance(law, str):
            law = self._get_law_from_string(law)

        law = np.asarray(law, dtype=bool)
        if law.shape != self.shape:
            raise ValueError(f"Law has shape {law.shape}, expected {self.shape}.")

        self.legal = np.logical_and(self.legal, law)

        conflict = np.argwhere(~law & (self.state != None))
        if len(conflict):
            raise ValueError(f"Law conflicts with occupied positions: {conflict.tolist()}")

    def reset_law(self) -> None:

        self.legal = np.ones(self.shape, dtype=bool)

    # method is_in_bounds = takes position tuple and returns whether it lies within the grid
    def is_in_bounds(
            self,
            pos: tuple[int, int, int]) -> bool:
        return len(pos) == len(self.shape) and all(0 <= p < s for p, s in zip(pos, self.shape))

    # method is_legal = takes position tuple and returns whether attribute legal is 1
    def is_legal(
            self,
            pos: tuple[int, int, int]) -> bool:

        if not self.is_in_bounds(pos):
            raise IndexError(f"Position {pos} is outside grid of shape {self.shape}")

        return bool(self.legal[pos])
        
    # method is_free = takes position tuple and returns whether attribute state is empty in that position
    def is_free(
            self,
            pos: tuple[int, int, int]) -> bool:

        if not self.is_in_bounds(pos):
            raise IndexError(f"Position {pos} is outside grid of shape {self.shape}")    

        return self.state[pos] is None    

    def get_rand_pos(
            self,
            rng: np.random.Generator) -> tuple[int, int, int]:

        candidates = np.argwhere(self.legal & (self.state == None))
        if len(candidates) == 0:
            raise ValueError("No legal free position left in the grid.")
        row = rng.integers(len(candidates))         
        return tuple(int(i) for i in candidates[row])

    # method add_object = takes object and position tuple. checks if legal and free, then fills into state
    def add_object(
            self,
            obj: Object,
            pos: tuple[int, int, int]) -> Object:
        
        if not self.is_legal(pos):
                raise ValueError(f"Position {pos} is not legal.")

        if not self.is_free(pos):
            raise ValueError(f"Position {pos} is already occupied.")

        if not isinstance(obj, Object):
            raise TypeError(f"Expected Object, got {type(obj).__name__}.")

        new_obj = replace(obj, id=self._next_id)
        self._next_id += 1
        self.state[pos] = new_obj

        return new_obj

    # method compute_all_relations = returns all existing relations based on current state