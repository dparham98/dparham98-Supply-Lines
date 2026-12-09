"""Builds Blender/Props/SupplyCrates/SupplyCrates.blend and exports both faction supply crate GLBs.

Run in headless Blender 4.5:
  blender -b --factory-startup --python-exit-code 1 -P Blender/Props/SupplyCrates/build/build_supply_crates.py

Outputs:
- Blender/Props/SupplyCrates/SupplyCrates.blend (contains both `cyborg_crate` and `knights_crate` collections)
- assets/models/props/supply_crate.glb          (Cyborg rugged diesel-industrial military crate)
- assets/models/props/supply_crate_knights.glb  (Arthurian Art Deco Sci-Fi sovereign reliquary crate)

Design contracts:
- Native world scale (1.0 in Godot), base at Z = 0, Z up
- Footprint strictly inside 0.94 x 0.94 m (fits cleanly inside one tile with generous margin)
- Both crates expose:
  - `team_color` and `team_color_glow` surfaces for `TeamPaint.apply()`
  - `resource_indicator` surfaces overridden at runtime in `supply_crate.gd` with the resource material
    (Energy cyan, Iron steel, Wood green, Coal amber, Food gold, or dim glass when Empty)
"""

from __future__ import annotations

import math
import os
from math import cos, pi, radians, sin

import bmesh
import bpy
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
PROP_DIR = os.path.normpath(os.path.join(HERE, ".."))
REPO_ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
BLEND_OUT = os.path.join(PROP_DIR, "SupplyCrates.blend")
CYBORG_GLB = os.path.join(REPO_ROOT, "assets", "models", "props", "supply_crate.glb")
KNIGHTS_GLB = os.path.join(REPO_ROOT, "assets", "models", "props", "supply_crate_knights.glb")

X = V((1.0, 0.0, 0.0))
Y = V((0.0, 1.0, 0.0))
Z = V((0.0, 0.0, 1.0))

MATERIAL_SPECS = {
    # Shared team & dynamic resource indicator materials
    "team_color":         ((0.028, 0.088, 0.44), 0.16, 0.42, None, 0.0),
    "team_color_shadow":  ((0.014, 0.040, 0.20), 0.12, 0.52, None, 0.0),
    "team_color_glow":    ((0.04, 0.22, 0.88), 0.10, 0.22, (0.05, 0.28, 0.98), 1.32),
    "resource_indicator": ((0.06, 0.07, 0.08), 0.20, 0.26, None, 0.0),  # Default empty-crate dim glass

    # Cyborg diesel-industrial military palette (matches Depot, Cargo Truck, Barracks, Tank Factory)
    "armor_olive":        ((0.155, 0.160, 0.132), 0.30, 0.54, None, 0.0),
    "armor_olive_light":  ((0.235, 0.240, 0.200), 0.28, 0.50, None, 0.0),
    "chassis_gunmetal":   ((0.068, 0.074, 0.082), 0.64, 0.40, None, 0.0),
    "dark_steel":         ((0.032, 0.036, 0.042), 0.58, 0.44, None, 0.0),
    "rust_oxide":         ((0.260, 0.095, 0.048), 0.42, 0.58, None, 0.0),
    "hazard_yellow":      ((0.820, 0.580, 0.045), 0.12, 0.46, None, 0.0),
    "cyborg_visor_red":   ((0.95, 0.12, 0.06), 0.10, 0.20, (1.0, 0.16, 0.06), 1.65),

    # Arthurian Art Deco Sci-Fi palette (Option B: neutral obsidian/ivory/gold + amber tech + team glow)
    "Ivory_Armor":        ((0.79, 0.75, 0.68), 0.14, 0.30, None, 0.0),
    "Ivory_Trim":         ((0.88, 0.85, 0.78), 0.18, 0.25, None, 0.0),
    "Obsidian_Roof":      ((0.052, 0.058, 0.072), 0.42, 0.32, None, 0.0),
    "Obsidian_Dark":      ((0.025, 0.032, 0.048), 0.45, 0.38, None, 0.0),
    "Heraldic_Brass":     ((0.76, 0.49, 0.12), 0.82, 0.24, None, 0.0),
    "Visor_Amber":        ((1.00, 0.72, 0.28), 0.12, 0.18, (1.00, 0.68, 0.22), 1.85),
}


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
    """Clean flat-shaded BMesh builder with per-face material slots."""

    def __init__(self, name: str):
        self.name = name
        self.bm = bmesh.new()
        self.face_mats: list[str] = []

    def _append_bm(self, sub: bmesh.types.BMesh, mat_name: str, recalc: bool = True) -> None:
        if recalc and len(sub.faces) > 0:
            bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        vmap = {v: self.bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.smooth = False
                self.face_mats.append(mat_name)
            except ValueError:
                pass
        sub.free()

    def add_box(self, center, size, mat: str, rot: Matrix | None = None, bevel: float = 0.0) -> None:
        sub = bmesh.new()
        xf = Matrix.Translation(V(center)) @ (rot if rot else Matrix.Identity(4)) @ Matrix.Diagonal((*V(size), 1.0))
        bmesh.ops.create_cube(sub, size=1.0, matrix=xf)
        if bevel > 0.0:
            bmesh.ops.bevel(sub, geom=sub.edges[:], offset=bevel, segments=1, profile=0.5, affect="EDGES")
        self._append_bm(sub, mat)

    def add_beam(self, p0: V, p1: V, width: float, depth: float, mat: str, side_hint: V | None = None, bevel: float = 0.0) -> None:
        p0, p1 = V(p0), V(p1)
        d = p1 - p0
        length = d.length
        if length < 1e-6:
            return
        u = d / length
        hint = side_hint if (side_hint is not None and abs(u.dot(side_hint.normalized())) < 0.98) else (Z if abs(u.z) < 0.95 else X)
        side = hint.cross(u).normalized()
        up = u.cross(side).normalized()
        rot = Matrix((
            (side.x, up.x, u.x, 0.0),
            (side.y, up.y, u.y, 0.0),
            (side.z, up.z, u.z, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        ))
        self.add_box((p0 + p1) * 0.5, (width, depth, length), mat, rot=rot, bevel=bevel)

    def add_cyl(self, p0, p1, r0: float, r1: float | None = None, seg: int = 8, mat: str = "chassis_gunmetal", cap: bool = True) -> None:
        p0, p1 = V(p0), V(p1)
        r1 = r0 if r1 is None else r1
        d = p1 - p0
        if d.length < 1e-6:
            return
        sub = bmesh.new()
        track = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        xf = Matrix.Translation((p0 + p1) * 0.5) @ track
        bmesh.ops.create_cone(sub, cap_ends=cap, cap_tris=False, segments=seg, radius1=max(r0, 1e-4), radius2=max(r1, 1e-4), depth=d.length, matrix=xf)
        self._append_bm(sub, mat)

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

    def add_frustum_poly(self, bot_xy: list[tuple[float, float]], top_xy: list[tuple[float, float]], z0: float, z1: float, mat: str) -> None:
        sub = bmesh.new()
        n = len(bot_xy)
        bv = [sub.verts.new(V((x, y, z0))) for x, y in bot_xy]
        tv = [sub.verts.new(V((x, y, z1))) for x, y in top_xy]
        sub.faces.new(list(reversed(bv)))
        sub.faces.new(tv)
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new((bv[i], bv[j], tv[j], tv[i]))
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

    def add_oct_ring(self, r_in: float, r_out: float, z0: float, z1: float, mat: str, segs: int = 8, rot_deg: float = 22.5) -> None:
        for i in range(segs):
            a0 = radians(rot_deg + (360.0 / segs) * i)
            a1 = radians(rot_deg + (360.0 / segs) * (i + 1))
            poly = [
                (r_in * cos(a0), r_in * sin(a0)),
                (r_out * cos(a0), r_out * sin(a0)),
                (r_out * cos(a1), r_out * sin(a1)),
                (r_in * cos(a1), r_in * sin(a1)),
            ]
            self.add_prism(poly, z0, z1, mat)

    def build(self, col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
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
        ob = bpy.data.objects.new(self.name, me)
        col.objects.link(ob)
        return ob


def chamfer_sq(half: float, cut: float) -> list[tuple[float, float]]:
    return [
        (-half + cut, -half), (half - cut, -half),
        (half, -half + cut), (half, half - cut),
        (half - cut, half), (-half + cut, half),
        (-half, half - cut), (-half, -half + cut),
    ]


# ---------------------------------------------------------------------------
# 1. Cyborg Military Industrial Supply Crate (0.90 x 0.90 x 0.78 m)
# ---------------------------------------------------------------------------


def build_cyborg_crate(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    pb = PartBuilder("cyborg_supply_crate")

    # Heavy dual forklift skid rails at base (Z = 0.00..0.10)
    for sx in (-1.0, 1.0):
        pb.add_box((sx * 0.30, 0.0, 0.045), (0.16, 0.84, 0.09), "dark_steel", bevel=0.012)
        pb.add_box((sx * 0.30, 0.0, 0.095), (0.19, 0.86, 0.03), "chassis_gunmetal", bevel=0.006)
    # Cross-brace floor deck
    pb.add_prism(chamfer_sq(0.43, 0.07), 0.085, 0.135, "chassis_gunmetal")

    # Main armored military olive-charcoal shipping container core (Z = 0.13..0.66)
    pb.add_prism(chamfer_sq(0.41, 0.065), 0.135, 0.655, "armor_olive")

    # 4 heavy bolted steel corner crash bumpers + rust-oxide clamp brackets + hazard warning stripes
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            pb.add_box((sx * 0.375, sy * 0.375, 0.40), (0.14, 0.14, 0.56), "chassis_gunmetal", bevel=0.014)
            # Raised stacking lug on top corner
            pb.add_box((sx * 0.365, sy * 0.365, 0.725), (0.13, 0.13, 0.095), "dark_steel", bevel=0.010)
            pb.add_box((sx * 0.365, sy * 0.365, 0.772), (0.07, 0.07, 0.02), "rust_oxide")
            # Heavy rust-oxide structural clamp collars at bottom and top of bumper
            for zc in (0.18, 0.62):
                pb.add_box((sx * 0.382, sy * 0.382, zc), (0.148, 0.148, 0.042), "rust_oxide", bevel=0.005)
            # Subtle industrial hazard-yellow base bumper stripe
            pb.add_box((sx * 0.39, sy * 0.39, 0.125), (0.125, 0.125, 0.035), "hazard_yellow")

    # All 4 walls: corrugated military steel ribs, team-color upper ID plate, and recessed resource gauge window!
    for rot_deg in (0.0, 90.0, 180.0, 270.0):
        a = radians(rot_deg)
        out = V((sin(a), -cos(a), 0.0))
        right = V((cos(a), sin(a), 0.0))
        rot_z = Matrix.Rotation(a, 4, "Z")

        # Vertical corrugated armor ribs on lower half (Z = 0.15..0.32)
        for dx in (-0.21, -0.07, 0.07, 0.21):
            p = out * 0.415 + right * dx + Z * 0.235
            pb.add_box(p, (0.055, 0.032, 0.165), "armor_olive_light", rot=rot_z, bevel=0.004)

        # Heavy recessed gunmetal bezel + glowing/colored `resource_indicator` cargo status bar (Z = 0.34..0.46)
        pb.add_box(out * 0.414 + Z * 0.40, (0.58, 0.038, 0.145), "dark_steel", rot=rot_z, bevel=0.006)
        pb.add_box(out * 0.425 + Z * 0.40, (0.50, 0.028, 0.095), "resource_indicator", rot=rot_z)
        # 2 tiny protective steel cage bars across the resource gauge window
        for dx in (-0.16, 0.16):
            pb.add_box(out * 0.436 + right * dx + Z * 0.40, (0.022, 0.018, 0.11), "chassis_gunmetal", rot=rot_z)

        # Upper bold `team_color` military stencil identification strip (Z = 0.50..0.61)
        pb.add_box(out * 0.415 + Z * 0.555, (0.56, 0.028, 0.105), "team_color", rot=rot_z, bevel=0.005)
        # Twin rust-oxide heavy lid-clasp latches securing top hatch
        for dx in (-0.22, 0.22):
            pb.add_box(out * 0.422 + right * dx + Z * 0.655, (0.055, 0.045, 0.085), "rust_oxide", rot=rot_z, bevel=0.005)

    # Heavy Armored Military Lid (Z = 0.655..0.755)
    pb.add_prism(chamfer_sq(0.40, 0.065), 0.655, 0.715, "chassis_gunmetal")
    pb.add_prism(chamfer_sq(0.32, 0.05), 0.715, 0.745, "armor_olive_light")

    # Top-down readability: recessed `resource_indicator` perimeter frame + bold Cyborg Delta Chevron (`team_color`)!
    for rot_deg in (0.0, 90.0, 180.0, 270.0):
        a = radians(rot_deg)
        out = V((sin(a), -cos(a), 0.0))
        rot_z = Matrix.Rotation(a, 4, "Z")
        pb.add_box(out * 0.275 + Z * 0.748, (0.34, 0.052, 0.018), "resource_indicator", rot=rot_z)

    # Raised Cyborg Faction Delta-Chevron Emblem in `team_color` on top lid (matches Depot/Cargo Truck/Barracks!)
    delta_uv = [
        (0.00,  0.19),
        (0.18, -0.14),
        (0.06, -0.07),
        (0.00, -0.17),
        (-0.06, -0.07),
        (-0.18, -0.14),
    ]
    pb.add_extruded_poly_frame(delta_uv, V((0.0, 0.0, 0.745)), X, Y, Z, 0.0, 0.024, "team_color")
    # Crisp glowing Cyborg red/team diagnostic pip on lid front edge
    pb.add_box((0.0, -0.355, 0.722), (0.14, 0.032, 0.022), "cyborg_visor_red")

    return pb.build(col, mats)


# ---------------------------------------------------------------------------
# 2. Arthurian Art Deco Sci-Fi Sovereign Supply Crate (0.90 x 0.90 x 0.82 m)
# ---------------------------------------------------------------------------


def build_knights_crate(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> bpy.types.Object:
    pb = PartBuilder("knights_supply_crate")

    # Stepped octagonal-chamfered Obsidian & Sovereign Gold plinth base (Z = 0.00..0.12)
    pb.add_prism(chamfer_sq(0.435, 0.105), 0.00, 0.075, "Obsidian_Dark")
    pb.add_prism(chamfer_sq(0.415, 0.095), 0.075, 0.115, "Heraldic_Brass")

    # Monolithic Pearl-Ivory chamfered Art Deco armored body (Z = 0.115..0.61)
    pb.add_frustum_poly(chamfer_sq(0.395, 0.090), chamfer_sq(0.382, 0.088), 0.115, 0.605, "Ivory_Armor")

    # 4 Stepped Chrysler-Deco Corner Fluted Pilasters with vertical `team_color_glow` light flutes!
    for i in range(4):
        ang = radians(45.0 + 90.0 * i)
        nrm = V((cos(ang), sin(ang), 0.0))
        tan = V((-sin(ang), cos(ang), 0.0))
        # Twin vertical brushed-gold Art Deco speed-ribs flanking each diagonal corner chamfer
        for s in (-1.0, 1.0):
            pb.add_beam(nrm * 0.455 + tan * (s * 0.068) + Z * 0.10, nrm * 0.440 + tan * (s * 0.064) + Z * 0.67, 0.036, 0.055, "Heraldic_Brass", side_hint=tan)
        # Stepped obsidian backing & vertical illuminated `team_color_glow` light-flute!
        pb.add_beam(nrm * 0.450 + Z * 0.13, nrm * 0.438 + Z * 0.62, 0.088, 0.036, "Obsidian_Dark", side_hint=tan)
        pb.add_beam(nrm * 0.464 + Z * 0.16, nrm * 0.452 + Z * 0.59, 0.048, 0.024, "team_color_glow", side_hint=tan)
        # Miniature stepped Art Deco spirelet finial crowning each corner (echoes the Keep's 4 corner spires!)
        pb.add_cyl(nrm * 0.425 + Z * 0.62, nrm * 0.420 + Z * 0.72, 0.058, 0.038, seg=6, mat="Heraldic_Brass")
        pb.add_cyl(nrm * 0.420 + Z * 0.72, nrm * 0.418 + Z * 0.77, 0.034, 0.008, seg=6, mat="team_color_glow")

    # All 4 Pearl-Ivory Facades: recessed gold-framed `resource_indicator` jewel band + Art Deco brass speed flutes!
    for rot_deg in (0.0, 90.0, 180.0, 270.0):
        a = radians(rot_deg)
        out = V((sin(a), -cos(a), 0.0))
        right = V((cos(a), sin(a), 0.0))
        rot_z = Matrix.Rotation(a, 4, "Z")

        # Twin brushed-gold horizontal Art Deco moldings framing the recessed resource channel (Z = 0.32..0.48)
        pb.add_box(out * 0.394 + Z * 0.40, (0.56, 0.034, 0.145), "Obsidian_Dark", rot=rot_z, bevel=0.005)
        pb.add_box(out * 0.402 + Z * 0.475, (0.58, 0.040, 0.028), "Heraldic_Brass", rot=rot_z, bevel=0.004)
        pb.add_box(out * 0.402 + Z * 0.325, (0.58, 0.040, 0.028), "Heraldic_Brass", rot=rot_z, bevel=0.004)
        # Sculpted glowing/colored `resource_indicator` jewel-bar
        pb.add_box(out * 0.408 + Z * 0.40, (0.50, 0.024, 0.095), "resource_indicator", rot=rot_z)

        # Central Art Deco gold diamond clasp overlapping the waist bar
        dia_uv = [(0.0, 0.075), (0.055, 0.0), (0.0, -0.075), (-0.055, 0.0)]
        pb.add_extruded_poly_frame(dia_uv, out * 0.415 + Z * 0.40, right, Z, out, 0.0, 0.022, "Heraldic_Brass")
        dia_in = [(0.0, 0.040), (0.028, 0.0), (0.0, -0.040), (-0.028, 0.0)]
        pb.add_extruded_poly_frame(dia_in, out * 0.432 + Z * 0.40, right, Z, out, 0.0, 0.014, "Visor_Amber")

        # Vertical brushed-gold Art Deco mini-flutes below & above the waist band
        for dx in (-0.17, 0.0, 0.17):
            pb.add_box(out * 0.398 + right * dx + Z * 0.215, (0.026, 0.022, 0.165), "Heraldic_Brass", rot=rot_z)
            pb.add_box(out * 0.394 + right * dx + Z * 0.545, (0.026, 0.022, 0.105), "Heraldic_Brass", rot=rot_z)

    # Stepped Obsidian-Slate & Sovereign Gold Ziggurat Lid (Option B miniature echo of the Keep's roof!)
    pb.add_prism(chamfer_sq(0.405, 0.092), 0.600, 0.635, "Heraldic_Brass")
    pb.add_frustum_poly(chamfer_sq(0.390, 0.090), chamfer_sq(0.275, 0.075), 0.635, 0.765, "Obsidian_Roof")
    pb.add_prism(chamfer_sq(0.285, 0.078), 0.758, 0.785, "Heraldic_Brass")
    pb.add_prism(chamfer_sq(0.245, 0.068), 0.785, 0.798, "Obsidian_Dark")

    # 4 Gold-Framed `team_color` Art Deco Chevron Inlays on the sloped lid facets!
    for rot_deg in (0.0, 90.0, 180.0, 270.0):
        a = radians(rot_deg)
        out_h = V((sin(a), -cos(a), 0.0))
        right = V((cos(a), sin(a), 0.0))
        sl_up = (V((0.0, 0.0, 0.130)) - out_h * 0.115).normalized()
        sl_nrm = right.cross(sl_up).normalized()
        if sl_nrm.dot(out_h) < 0:
            sl_nrm = -sl_nrm
        c = out_h * 0.332 + Z * 0.700
        frame_uv = [(-0.20, -0.068), (0.20, -0.068), (0.145, 0.068), (-0.145, 0.068)]
        team_uv = [(-0.175, -0.052), (0.175, -0.052), (0.125, 0.052), (-0.125, 0.052)]
        pb.add_extruded_poly_frame(frame_uv, c, right, sl_up, sl_nrm, -0.005, 0.015, "Heraldic_Brass")
        pb.add_extruded_poly_frame(team_uv, c, right, sl_up, sl_nrm, 0.008, 0.022, "team_color")

    # Converging diagonal brushed-gold corner ribs up the ziggurat lid
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            pb.add_beam(V((sx * 0.34, sy * 0.34, 0.635)), V((sx * 0.235, sy * 0.235, 0.772)), 0.042, 0.036, "Heraldic_Brass")

    # Top-down readability: concentric octagonal `resource_indicator` jewel ring + Civic Upright Sword & Sunburst!
    pb.add_oct_ring(0.165, 0.225, 0.790, 0.808, "resource_indicator", segs=8, rot_deg=22.5)
    pb.add_cyl((0.0, 0.0, 0.795), (0.0, 0.0, 0.812), 0.145, 0.135, seg=8, mat="Heraldic_Brass")

    # Embossed 8-Point Sunburst & Upright Sword Civic Crest on Top Medallion (Z = 0.812..0.830)
    star_pts = []
    for k in range(16):
        ang = k * (pi / 8.0)
        r = (0.122 if (k % 4 == 0) else 0.088) if k % 2 == 0 else 0.030
        star_pts.append((sin(ang) * r, cos(ang) * r))
    pb.add_extruded_poly_frame(star_pts, V((0.0, 0.0, 0.812)), X, Y, Z, 0.0, 0.010, "Heraldic_Brass")
    sword_blade = [(-0.015, -0.042), (0.015, -0.042), (0.011, 0.095), (0.0, 0.128), (-0.011, 0.095)]
    sword_guard = [(-0.052, -0.054), (0.052, -0.054), (0.044, -0.034), (-0.044, -0.034)]
    sword_grip = [(-0.012, -0.115), (0.012, -0.115), (0.012, -0.050), (-0.012, -0.050)]
    pb.add_extruded_poly_frame(sword_blade, V((0.0, 0.0, 0.818)), X, Y, Z, 0.0, 0.014, "Ivory_Trim")
    pb.add_extruded_poly_frame(sword_guard, V((0.0, 0.0, 0.818)), X, Y, Z, 0.0, 0.016, "Heraldic_Brass")
    pb.add_extruded_poly_frame(sword_grip, V((0.0, 0.0, 0.818)), X, Y, Z, 0.0, 0.012, "Heraldic_Brass")

    return pb.build(col, mats)


def export_single(ob: bpy.types.Object, filepath: str) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    saved_loc = ob.location.copy()
    ob.location = (0.0, 0.0, 0.0)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
    )
    ob.location = saved_loc
    tris = sum(max(0, len(p.vertices) - 2) for p in ob.data.polygons)
    pts = [v.co for v in ob.data.vertices]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    print(f"EXPORTED {os.path.basename(filepath)}: {tris} tris | bounds ({mn[0]:.3f},{mn[1]:.3f},{mn[2]:.3f})..({mx[0]:.3f},{mx[1]:.3f},{mx[2]:.3f})")
    assert mx[0] - mn[0] < 0.98 and mx[1] - mn[1] < 0.98, f"{ob.name} exceeds 1-tile footprint!"
    assert mn[2] >= -0.005, f"{ob.name} dips below Z=0!"


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    mats = build_materials()

    cyb_col = bpy.data.collections.new("cyborg_crate")
    knt_col = bpy.data.collections.new("knights_crate")
    scene.collection.children.link(cyb_col)
    scene.collection.children.link(knt_col)

    cyb = build_cyborg_crate(cyb_col, mats)
    knt = build_knights_crate(knt_col, mats)

    # Export each centered at (0, 0, 0)
    export_single(cyb, CYBORG_GLB)
    export_single(knt, KNIGHTS_GLB)

    # Offset slightly in the saved .blend so both crates sit cleanly side-by-side in Blender viewport!
    cyb.location = (-0.72, 0.0, 0.0)
    knt.location = ( 0.72, 0.0, 0.0)

    os.makedirs(PROP_DIR, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT, compress=True)
    print("SAVED", BLEND_OUT)


if __name__ == "__main__":
    main()
