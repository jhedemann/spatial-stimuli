"""
Defines the Scene class and useful methods surrounding it.
"""

from dataclasses import dataclass, field
from pathlib import Path
import numpy as np
import bpy
import bmesh
from mathutils import Vector


from .grid import GridFrame, GridSpace, ensure_default_camera, ensure_default_lights, ensure_default_world
from .entity import Object

class Scene:
    """
    Represents the full 3D scene of grid and objects in Blender.

    Attributes:
    frame = GridFrame object storing the physical 3D grid
    space = GridSpace object storing the position logic of objects in the 3D grid
    _bpy_objs = Dictionary that links Blender objects to Object objects via Object.id
    """

    def __init__(
            self,
            frame: GridFrame,
            space: GridSpace):

        if frame.shape != space.shape:
            raise ValueError("Shapes of GridFrame and GridSpace object do not align.")
        
        self.frame = frame
        self.space = space
        self._bpy_objs: dict[int, bpy.types.Object] = {} # key: Object.id, value: Blender object
        self.fill: float = 0.8 # sizing parameter for imported objects
        self.fill = 0.7 # target size as volume-equivalent cube
        self.max_fill = 0.85 # longest side may at most fill this much of the cell

    # method _spawn = takes on Object object and position tuple and places the corresponding mesh in the scene
    def _spawn(
            self,
            obj: Object,
            pos: tuple[int, int, int]) -> bpy.types.Object:

        if obj.mesh is None:
            raise ValueError(f"Object {obj.name!r} has no mesh path.")

        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(obj.mesh))
        imported = [o for o in bpy.data.objects if o not in before]
        bpy.context.view_layer.update()          # makes matrix_world valid for the new objects

        corners = [o.matrix_world @ Vector(c)
                for o in imported if o.type == "MESH"
                for c in o.bound_box]
        if not corners:
            raise ValueError(f"{obj.mesh} contains no meshes")
        lo = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
        hi = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
        center = (lo + hi) / 2
        ext = hi - lo
        largest = max(ext)
        size = (ext.x * ext.y * ext.z) ** (1 / 3)   # volume-equivalent cube side

        top_level = [o for o in imported if o.parent is None]
        for o in top_level:
            o.location -= center

        holder = bpy.data.objects.new(f"stim_{obj.id}_{obj.name}", None)
        bpy.context.scene.collection.objects.link(holder)
        holder.parent = self.frame.root
        holder.location = self.frame.get_cell_center(pos)
        target = self.fill * self.frame.cell_size
        s = target / size
        s = min(s, self.max_fill * self.frame.cell_size / largest)
        holder.scale = [s] * 3

        for o in top_level:
            o.parent = holder

        return holder

    # method build = builds the 3D scene based on its current state:
    # grid size and shape determined by frame attribute
    # objects and positions determined by space attribute
    def build(self) -> None:

        self.clear()
        self.frame.build()

        for pos, obj in np.ndenumerate(self.space.state):
            if obj is not None:
                self._bpy_objs[obj.id] = self._spawn(obj, pos)

        panels = set()
        for pos, obj in np.ndenumerate(self.space.state):
            if obj is not None:
                for axis in range(3):
                    cell = list(pos)
                    cell[axis] = 0
                    panels.add((axis, tuple(cell)))

        for axis, cell in sorted(panels):
            self.frame.add_panel(cell, axis)

        ensure_default_camera()
        ensure_default_lights()
        ensure_default_world()

        # while WIP save files
        # bpy.ops.wm.save_as_mainfile(filepath=str(Path("scene_test.blend").resolve()))

    # method clear = clears all Blender objects and from self and from self.frame
    def clear(self) -> None:
        """Remove all blender objects created by build(). Leaves self.space untouched"""

        for holder in self._bpy_objs.values():
            try:
                children = list(holder.children_recursive)
            except ReferenceError:          # already deleted (e.g. by hand in the UI)
                continue
            for child in children:
                bpy.data.objects.remove(child, do_unlink=True)
            bpy.data.objects.remove(holder, do_unlink=True)
        self._bpy_objs.clear()

        self.frame.clear()

        bpy.data.orphans_purge(do_recursive=True)

    # method render = takes filepath, desired format, and resolution and renders the current state of the scene as a PNG file
    def render(
            self,
            filepath: Path | str,
            format: str = "PNG",
            resolution: tuple[int, int] = (1920, 1080)) -> None:

        sc = bpy.context.scene

        if sc.camera is None:
            raise RuntimeError("No active camera. Call ensure_default_camera() first.")

        sc.render.engine = "BLENDER_EEVEE"
        sc.render.resolution_x = resolution[0]
        sc.render.resolution_y = resolution[1]
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = format
        sc.render.filepath = str(Path(filepath).resolve())

        bpy.ops.render.render(write_still=True)

    def save(
            self,
            filepath: Path | str) -> None:

        if isinstance(filepath, Path):
            bpy.ops.wm.save_as_mainfile(filepath=str(filepath.resolve()))
        else:
            bpy.ops.wm.save_as_mainfile(filepath=filepath)
