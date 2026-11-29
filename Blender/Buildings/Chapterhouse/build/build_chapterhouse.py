"""Builds Blender/Buildings/Chapterhouse/Chapterhouse.blend procedurally.

Run in headless Blender 4.5:
  blender --background --python build_chapterhouse.py

Conventions:
- Forward / academy gate: -Y in Blender (+Z in Godot after glTF export)
- Base grounded at Z = 0, Z up, world metres
- Footprint 6 x 6 m: outer geometry strictly inside X, Y in [-2.88, +2.88]
- Max height strictly < 6.75 m (distinctly lower than Keep's 7.53 m, well below 12 m Drones)
- Flat PBR materials only; `team_color` & `team_color_shadow` match scripts/components/team_paint.gd
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace
from math import cos, pi, radians, sin

import bmesh
import bpy
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "Chapterhouse.blend"))

X = V((1.0, 0.0, 0.0))
Y = V((0.0, 1.0, 0.0))
Z = V((0.0, 0.0, 1.0))

MATERIAL_SPECS = {
    "Ivory_Armor":        ((0.83, 0.82, 0.73), 0.35, 0.43, None, 0.0),
    "Satin_Silver":       ((0.69, 0.72, 0.73), 0.55, 0.40, None, 0.0),
    "Recessed_Steel":     ((0.25, 0.29, 0.32), 0.65, 0.43, None, 0.0),
    "Heraldic_Brass":     ((0.71, 0.44, 0.12), 0.65, 0.37, None, 0.0),
    "team_color":         ((0.025, 0.075, 0.38), 0.08, 0.64, None, 0.0),
    "team_color_shadow":  ((0.013, 0.033, 0.18), 0.04, 0.70, None, 0.0),
    "Harness_Leather":    ((0.044, 0.034, 0.027), 0.00, 0.64, None, 0.0),
    "Sack_Cloth":         ((0.34, 0.28, 0.20), 0.00, 0.85, None, 0.0),
    "Visor_Amber":        ((1.00, 0.69, 0.29), 0.14, 0.20, (1.0, 0.65, 0.22), 2.2),
    "Keep_Interior_Dark": ((0.022, 0.025, 0.030), 0.10, 0.85, None, 0.0),
}


sys.path.insert(0, HERE)
from chapter_gate import PALETTE, wall_shell
from chapter_academy import armored_leaf, fit_hall, guardroom_gate, inner_armory, side_cladding, squad_standard
from chapter_range_control import STATION_PALETTE, decorate_signal
from chapter_yard import decorate_floor
from chapter_muster import decorate_armory
from chapter_roof import decorate_roof
from chapter_gallery import decorate_rear_gable

MATERIAL_SPECS.update(PALETTE)
MATERIAL_SPECS.update(STATION_PALETTE)
art_api = SimpleNamespace(V=V, Matrix=Matrix)


def build_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}
    for name, (col, met, rough, emis, strength) in MATERIAL_SPECS.items():
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Metallic"].default_value = met
        bsdf.inputs["Roughness"].default_value = rough
        if emis is not None and strength > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*emis, 1.0)
            bsdf.inputs["Emission Strength"].default_value = strength
        mat.diffuse_color = (*col, 1.0)
        mats[name] = mat
    return mats


class PartBuilder:
    """Accumulates flat-shaded sub-meshes with per-face materials under one pivot."""

    def __init__(self, name: str, origin: tuple[float, float, float] = (0.0, 0.0, 0.0)):
        self.name = name
        self.origin = V(origin)
        self.bm = bmesh.new()
        self.face_mats: list[str] = []

    def _to_local(self, p) -> V:
        return V(p) - self.origin

    def _append_bm(self, sub_bm: bmesh.types.BMesh, mat_name: str, recalc: bool = True) -> None:
        if recalc and len(sub_bm.faces) > 0:
            bmesh.ops.recalc_face_normals(sub_bm, faces=sub_bm.faces[:])
        vert_map = {v: self.bm.verts.new(self._to_local(v.co)) for v in sub_bm.verts}
        for f in sub_bm.faces:
            try:
                nf = self.bm.faces.new([vert_map[v] for v in f.verts])
                nf.smooth = False
                self.face_mats.append(mat_name)
            except ValueError:
                pass
        sub_bm.free()

    def add_box(self, center, size, mat: str, rot: Matrix | None = None, bevel: float = 0.0) -> None:
        sub = bmesh.new()
        xf = Matrix.Translation(V(center)) @ (rot if rot else Matrix.Identity(4)) @ Matrix.Diagonal((*V(size), 1.0))
        bmesh.ops.create_cube(sub, size=1.0, matrix=xf)
        if bevel > 0.0:
            bmesh.ops.bevel(sub, geom=sub.edges[:], offset=bevel, segments=1, profile=0.5, affect="EDGES")
        self._append_bm(sub, mat)

    def add_span(self, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float, mat: str, bevel: float = 0.0) -> None:
        self.add_box(
            ((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5),
            (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)),
            mat,
            bevel=bevel,
        )

    def add_cyl(self, p0, p1, r0: float, r1: float | None = None, seg: int = 8, mat: str = "Recessed_Steel", cap: bool = True, twist_rad: float = 0.0) -> None:
        p0, p1 = V(p0), V(p1)
        r1 = r0 if r1 is None else r1
        d = p1 - p0
        if d.length < 1e-6:
            return
        sub = bmesh.new()
        track = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        xf = Matrix.Translation((p0 + p1) * 0.5) @ track @ Matrix.Rotation(twist_rad, 4, "Z")
        bmesh.ops.create_cone(sub, cap_ends=cap, cap_tris=False, segments=seg, radius1=max(r0, 1e-4), radius2=max(r1, 1e-4), depth=d.length, matrix=xf)
        self._append_bm(sub, mat)

    def add_sphere(self, center, r: float, mat: str, scale=(1.0, 1.0, 1.0), sub: int = 2) -> None:
        bm = bmesh.new()
        xf = Matrix.Translation(V(center)) @ Matrix.Diagonal((*scale, 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=xf)
        self._append_bm(bm, mat)

    def add_prism(self, poly_xy: list[tuple[float, float]], z0: float, z1: float, mat: str) -> None:
        sub = bmesh.new()
        n = len(poly_xy)
        bot = [sub.verts.new(V((x, y, z0))) for x, y in poly_xy]
        top = [sub.verts.new(V((x, y, z1))) for x, y in poly_xy]
        sub.faces.new(list(reversed(bot)))
        sub.faces.new(top)
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new((bot[i], bot[j], top[j], top[i]))
        self._append_bm(sub, mat, recalc=True)

    def add_extruded_poly_frame(self, poly_uv, origin: V, right: V, up: V, outward: V, d0: float, d1: float, mat: str) -> None:
        sub = bmesh.new()
        n = len(poly_uv)
        r0 = [sub.verts.new(origin + right * u + up * v + outward * d0) for u, v in poly_uv]
        r1 = [sub.verts.new(origin + right * u + up * v + outward * d1) for u, v in poly_uv]
        sub.faces.new(list(reversed(r0)))
        sub.faces.new(r1)
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new((r0[i], r0[j], r1[j], r1[i]))
        self._append_bm(sub, mat, recalc=True)

    def add_frustum_shell(self, bot_pts, top_pts, mat: str) -> None:
        sub = bmesh.new()
        bv = [sub.verts.new(V(p)) for p in bot_pts]
        tv = [sub.verts.new(V(p)) for p in top_pts]
        n = len(bv)
        sub.faces.new(list(reversed(bv)))
        sub.faces.new(tv)
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new((bv[i], bv[j], tv[j], tv[i]))
        self._append_bm(sub, mat, recalc=True)

    def build(self, collection: bpy.types.Collection, parent: bpy.types.Object, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
        me = bpy.data.meshes.new(self.name)
        mat_order: list[str] = []
        mat_idx: dict[str, int] = {}
        for mname in self.face_mats:
            if mname not in mat_idx:
                mat_idx[mname] = len(mat_order)
                mat_order.append(mname)
                me.materials.append(mats[mname])

        self.bm.faces.ensure_lookup_table()
        for fc, mname in zip(self.bm.faces, self.face_mats):
            fc.material_index = mat_idx[mname]
            fc.smooth = False

        self.bm.to_mesh(me)
        self.bm.free()

        bpy.context.view_layer.update()
        parent_world = parent.matrix_world.translation.copy()
        obj = bpy.data.objects.new(self.name, me)
        collection.objects.link(obj)
        obj.parent = parent
        obj.location = self.origin - parent_world
        return obj


def add_starburst_and_sword(
    pb: PartBuilder,
    center: V,
    outward: V,
    up_hint: V,
    scale: float,
    star_mat: str = "Heraldic_Brass",
    sword_mat: str = "Satin_Silver",
) -> None:
    out = outward.normalized()
    right = up_hint.cross(out)
    if right.length < 1e-4:
        right = X.cross(out)
    right.normalize()
    up = out.cross(right).normalized()

    star_pts = []
    for k in range(16):
        ang = k * (pi / 8.0)
        r = (0.145 if (k % 4 == 0) else 0.112) * scale if k % 2 == 0 else 0.036 * scale
        star_pts.append((sin(ang) * r, cos(ang) * r))
    pb.add_extruded_poly_frame(star_pts, center, right, up, out, 0.0, 0.018 * scale, star_mat)

    blade_pts = [
        (-0.015 * scale, -0.055 * scale),
        ( 0.015 * scale, -0.055 * scale),
        ( 0.011 * scale,  0.140 * scale),
        ( 0.000 * scale,  0.175 * scale),
        (-0.011 * scale,  0.140 * scale),
    ]
    pb.add_extruded_poly_frame(blade_pts, center, right, up, out, 0.014 * scale, 0.032 * scale, sword_mat)
    guard_pts = [
        (-0.058 * scale, -0.068 * scale),
        ( 0.058 * scale, -0.068 * scale),
        ( 0.050 * scale, -0.044 * scale),
        (-0.050 * scale, -0.044 * scale),
    ]
    pb.add_extruded_poly_frame(guard_pts, center, right, up, out, 0.012 * scale, 0.036 * scale, sword_mat)
    grip_pts = [
        (-0.011 * scale, -0.145 * scale),
        ( 0.011 * scale, -0.145 * scale),
        ( 0.011 * scale, -0.066 * scale),
        (-0.011 * scale, -0.066 * scale),
    ]
    pb.add_extruded_poly_frame(grip_pts, center, right, up, out, 0.014 * scale, 0.030 * scale, sword_mat)
    pommel_pts = [
        (-0.022 * scale, -0.168 * scale),
        ( 0.000 * scale, -0.182 * scale),
        ( 0.022 * scale, -0.168 * scale),
        ( 0.016 * scale, -0.142 * scale),
        (-0.016 * scale, -0.142 * scale),
    ]
    pb.add_extruded_poly_frame(pommel_pts, center, right, up, out, 0.014 * scale, 0.034 * scale, sword_mat)


def oct_pts(cx: float, cy: float, r: float, rot_deg: float = 22.5) -> list[tuple[float, float]]:
    return [(cx + r * cos(radians(rot_deg + 45.0 * k)), cy + r * sin(radians(rot_deg + 45.0 * k))) for k in range(8)]


# ---------------------------------------------------------------------------
# 1. Foundation Plinth (6x6 footprint strictly inside [-2.86, +2.86])
# ---------------------------------------------------------------------------


def build_plinth(col, root, mats) -> bpy.types.Object:
    pb = PartBuilder("plinth", (0.0, 0.0, 0.0))

    for side in (-1,1):
        pb.add_box((side*2.52,2.48,.19),(.64,.64,.34),"Recessed_Steel",bevel=.025)
        pb.add_box((side*2.52,2.48,.37),(.48,.48,.08),"Satin_Silver",bevel=.015)
    decorate_floor(pb)

    return pb.build(col, root, mats)


# ---------------------------------------------------------------------------
# 2. Armored guardroom and viewing gallery
# ---------------------------------------------------------------------------


def build_nave_walls(col, root, mats) -> bpy.types.Object:
    nw = PartBuilder("nave_walls", (0.0, 0.10, 0.0))

    wall_shell(nw)
    side_cladding(nw)

    return fit_hall(nw).build(col, root, mats)


# ---------------------------------------------------------------------------
# 3. Upright sword stand, kite shields and marine rifle cradles
# ---------------------------------------------------------------------------


def build_armory_rack(col, root, mats) -> bpy.types.Object:
    ar = PartBuilder("armory_rack", (0,-1.36,0))
    decorate_armory(ar)
    return ar.build(col,root,mats)


# ---------------------------------------------------------------------------
# 4. Academy gate, armored double doors and training indicator (-Y)
# ---------------------------------------------------------------------------


def build_portal(col, root, mats) -> tuple[bpy.types.Object, bpy.types.Object, bpy.types.Object, bpy.types.Object]:
    pf = PartBuilder("portal_frame", (0.0, -2.42, 0.0))

    guardroom_gate(pf)
    pf_obj = fit_hall(pf).build(col, root, mats)

    # Armored Double Doors (`portal_door_L`, `portal_door_R`), pivoted cleanly on outer hinge line
    doors = []
    for side, sname in ((-1.0, "portal_door_L"), (1.0, "portal_door_R")):
        hx = side * 0.92
        hy = -2.66
        d_pb = PartBuilder(sname, (hx, hy, 1.38))
        armored_leaf(d_pb, side)
        doors.append(fit_hall(d_pb).build(col, pf_obj, mats))

    # Warm vestibule hearth glow panel revealed cleanly when doors swing wide open
    hg = PartBuilder("portal_hearth_glow", (0.0, -2.30, 1.25))
    inner_armory(hg)
    hg_obj = fit_hall(hg).build(col, pf_obj, mats)

    return pf_obj, doors[0], doors[1], hg_obj


# ---------------------------------------------------------------------------
# 5. Enamel roof, observation booth and squad standards
# ---------------------------------------------------------------------------


def build_roof_and_banners(col, root, mats) -> tuple[bpy.types.Object, bpy.types.Object, list[bpy.types.Object]]:
    rf = PartBuilder("roof", (0.0, 0.10, 3.12))

    # Main steep gothic gable roof (eaves Z=3.08 +-2.48 X -> ridge Z=4.90 along Y)
    eave_z, ridge_z = 3.08, 4.90
    y0, y1 = -2.22, 2.48
    # Build solid triangular prism for pitched roof with brass verge borders
    sub = bmesh.new()
    v_fl = sub.verts.new(V((-2.48, y0, eave_z)))
    v_fr = sub.verts.new(V(( 2.48, y0, eave_z)))
    v_ft = sub.verts.new(V(( 0.00, y0, ridge_z)))
    v_bl = sub.verts.new(V((-2.48, y1, eave_z)))
    v_br = sub.verts.new(V(( 2.48, y1, eave_z)))
    v_bt = sub.verts.new(V(( 0.00, y1, ridge_z)))
    sub.faces.new((v_fl, v_fr, v_ft))
    sub.faces.new((v_br, v_bl, v_bt))
    sub.faces.new((v_fl, v_ft, v_bt, v_bl))
    sub.faces.new((v_fr, v_br, v_bt, v_ft))
    sub.faces.new((v_fl, v_bl, v_br, v_fr))
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
    # Tag gable triangle ends Ivory_Armor and steep sloped faces team_color
    vmap = {v: rf.bm.verts.new(rf._to_local(v.co)) for v in sub.verts}
    for fc in sub.faces:
        nf = rf.bm.faces.new([vmap[v] for v in fc.verts])
        nf.smooth = False
        mat_pick = "Ivory_Armor" if abs(fc.normal.y) > 0.7 else ("Recessed_Steel" if fc.normal.z < -0.5 else "team_color")
        rf.face_mats.append(mat_pick)
    sub.free()

    # Brass roof ridge beam, eave gutters & 2 side dormer armor accents
    rf.add_cyl((0.0, y0 - 0.04, ridge_z), (0.0, y1 + 0.04, ridge_z), 0.09, 0.09, seg=6, mat="Heraldic_Brass")
    for gy in (y0, y1):
        rf.add_cyl((-2.48, gy, eave_z), (0.0, gy, ridge_z + 0.03), 0.06, 0.06, seg=6, mat="Heraldic_Brass")
        rf.add_cyl(( 2.48, gy, eave_z), (0.0, gy, ridge_z + 0.03), 0.06, 0.06, seg=6, mat="Heraldic_Brass")
    for sx in (-1.0, 1.0):
        rf.add_span(sx * 2.42, sx * 2.52, y0 - 0.04, y1 + 0.04, eave_z - 0.05, eave_z + 0.06, "Satin_Silver")

    decorate_roof(rf, art_api)
    decorate_rear_gable(rf, art_api)

    roof_obj = fit_hall(rf).build(col, root, mats)

    # Animated amber ready signal inside the observation booth
    bc = PartBuilder("belfry_beacon", (0.0, 0.14, 5.44))
    decorate_signal(bc, art_api)
    bc_obj = fit_hall(bc).build(col, roof_obj, mats)

    # 2 Flanking Swallowtail Chapterhouse Banners on front wall (-Y)
    banners: list[bpy.types.Object] = []
    for side, bname in ((-1.0, "banner_front_L"), (1.0, "banner_front_R")):
        pos = V((side * 1.84, -2.06, 2.74))
        bp = PartBuilder(bname, tuple(pos))
        squad_standard(bp, side)
        banners.append(fit_hall(bp).build(col, root, mats))

    return roof_obj, bc_obj, banners


# ---------------------------------------------------------------------------
# Assemble Scene & Save Chapterhouse.blend
# ---------------------------------------------------------------------------


def build_chapterhouse() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    col = bpy.data.collections.new("chapterhouse")
    scene.collection.children.link(col)

    root = bpy.data.objects.new("chapterhouse_root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 1.0
    col.objects.link(root)

    mats = build_materials()

    plinth = build_plinth(col, root, mats)
    walls = build_nave_walls(col, root, mats)
    rack = build_armory_rack(col, root, mats)
    portal, door_l, door_r, hearth = build_portal(col, root, mats)
    roof, beacon, banners = build_roof_and_banners(col, root, mats)

    all_meshes = [plinth, walls, rack, portal, door_l, door_r, hearth, roof, beacon, *banners]

    bpy.context.view_layer.update()
    mn = V((1e9, 1e9, 1e9))
    mx = V((-1e9, -1e9, -1e9))
    tri_count = 0
    for ob in all_meshes:
        tri_count += sum(max(1, len(p.vertices) - 2) for p in ob.data.polygons)
        for corner in ob.bound_box:
            wc = ob.matrix_world @ V(corner)
            mn.x, mn.y, mn.z = min(mn.x, wc.x), min(mn.y, wc.y), min(mn.z, wc.z)
            mx.x, mx.y, mx.z = max(mx.x, wc.x), max(mx.y, wc.y), max(mx.z, wc.z)

    assert mn.x >= -2.92 and mx.x <= 2.92, f"X footprint exceeded 6x6 m: [{mn.x:.3f}, {mx.x:.3f}]"
    assert mn.y >= -2.92 and mx.y <= 2.92, f"Y footprint exceeded 6x6 m: [{mn.y:.3f}, {mx.y:.3f}]"
    assert mn.z >= -0.02 and mx.z <= 6.75, f"Z bounds unexpected: [{mn.z:.3f}, {mx.z:.3f}]"

    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.shading.color_type = "MATERIAL"
            space.overlay.show_overlays = False
            view = space.region_3d
            view.view_perspective = "ORTHO"
            view.view_distance = 10.9
            view.view_location = (0, 0, 1.82)
            view.view_rotation = V((5.3, 10.5, -8.5)).to_track_quat("-Z", "Y")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    print(f"BUILT {OUT} | parts={len(all_meshes)} tris={tri_count} | bounds=({mn.x:.2f}..{mx.x:.2f}, {mn.y:.2f}..{mx.y:.2f}, {mn.z:.2f}..{mx.z:.2f})")


if __name__ == "__main__":
    build_chapterhouse()
