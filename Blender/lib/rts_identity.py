"""Helpers for making a unit read from the game camera, where a soldier is about 25 pixels tall and seen from
above: one bold block of colour in a place no other unit uses, and plates that stay light instead of mirroring
the sky. Used by the rts_identity.py script beside each model."""
import bpy


def material(name):
    found = bpy.data.materials.get(name)
    if found is None:
        raise KeyError("no material named %r" % name)
    return found


def slot_of(obj, mat):
    """The object's slot holding `mat`, added if it has none."""
    for index, held in enumerate(obj.data.materials):
        if held == mat:
            return index
    obj.data.materials.append(mat)
    return len(obj.data.materials) - 1


def repaint(obj_name, from_names, to_name, keep=None):
    """Moves the faces of `obj_name` that use any of `from_names` to material `to_name`. `keep(centre, normal)`,
    given a face's centre and normal in world space at rest, picks the faces; all of them without it. Returns the
    area moved, in square metres."""
    obj = bpy.data.objects[obj_name]
    target = slot_of(obj, material(to_name))
    sources = {i for i, held in enumerate(obj.data.materials) if held is not None and held.name in from_names}
    world = obj.matrix_world
    turn = world.to_3x3()
    moved = 0.0
    for face in obj.data.polygons:
        if face.material_index not in sources:
            continue
        if keep is not None and not keep(world @ face.center, (turn @ face.normal).normalized()):
            continue
        face.material_index = target
        moved += face.area
    obj.data.update()
    return moved


def height_band(obj_name, low, high):
    """A `keep` for repaint: faces whose centre lies between two fractions of the object's height."""
    obj = bpy.data.objects[obj_name]
    heights = [(obj.matrix_world @ v.co).z for v in obj.data.vertices]
    bottom, top = min(heights), max(heights)
    a, b = bottom + (top - bottom) * low, bottom + (top - bottom) * high
    return lambda centre, normal: a <= centre.z <= b


def set_surface(name, metallic=None, roughness=None, colour=None):
    shader = next(n for n in material(name).node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if metallic is not None:
        shader.inputs["Metallic"].default_value = metallic
    if roughness is not None:
        shader.inputs["Roughness"].default_value = roughness
    if colour is not None:
        shader.inputs["Base Color"].default_value = (*colour, 1.0)


def save_in_place():
    """Saves the open working file without leaving a .blend1 beside it."""
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile()
