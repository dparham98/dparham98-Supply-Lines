"""Builds Blender/Buildings/Keep/Keep.blend from scratch: the Arthurian Art Deco Sci-Fi Keep.

Run in headless Blender 4.5:
  blender --background --python build_keep.py

Rebuilds the entire `keep` collection from scratch in the faction's sovereign
Arthurian Art Deco Sci-Fi visual identity (pearl ivory monoliths, obsidian alloy,
brushed sovereign gold fluting, faceted Royal Enamel stepped ziggurat roof,
illuminated `team_color_glow` Art Deco dragon-wing reliefs and light flutes,
and an elevated rooftop Air-Balloon Sky-Dock).

Contracts:
- Forward / Grand Sally-Port Gatehouse: -Y in Blender (+Z in Godot after glTF export)
- Base at Z = 0, Z up, world metres
- Footprint 10 x 10 m: outer geometry kept strictly inside 9.8 x 9.8 m ([-4.88, +4.88])
- Max height strictly < 9.5 m (clear of 12 m Drones)
- Required named nodes: plinth, corner_tower_FL/FR/BL/BR, bastion_walls,
  gatehouse_frame, portcullis, gate_hearth_glow, receiving_bay, bay_lantern,
  roof (with Royal_Enamel surface), banner_front_L/R, banner_side_L/R,
  balloon_pad (Z > 6.5), mooring_clamp_01..04, pad_beacon_01..04.
"""

from __future__ import annotations

import math
import os
from math import cos, pi, radians, sin

import bmesh
import bpy
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "Keep.blend"))

X = V((1.0, 0.0, 0.0))
Y = V((0.0, 1.0, 0.0))
Z = V((0.0, 0.0, 1.0))

# Arthurian Art Deco Sci-Fi Palette (aligned with Wyrm-Chariot & TeamPaint)
# (Base Color linear RGB, Metallic, Roughness, Emission RGB or None, Emission Strength)
MATERIAL_SPECS = {
    "Ivory_Armor":        ((0.79, 0.75, 0.68), 0.14, 0.30, None, 0.0),
    "Ivory_Trim":         ((0.88, 0.85, 0.78), 0.18, 0.25, None, 0.0),
    "Satin_Silver":       ((0.68, 0.72, 0.76), 0.62, 0.30, None, 0.0),
    "Recessed_Steel":     ((0.055, 0.068, 0.092), 0.58, 0.34, None, 0.0),
    "Obsidian_Dark":      ((0.025, 0.032, 0.048), 0.45, 0.38, None, 0.0),
    "Obsidian_Roof":      ((0.052, 0.058, 0.072), 0.42, 0.32, None, 0.0),
    "Heraldic_Brass":     ((0.76, 0.49, 0.12), 0.82, 0.24, None, 0.0),
    "team_color":         ((0.028, 0.088, 0.44), 0.16, 0.42, None, 0.0),
    "team_color_shadow":  ((0.014, 0.040, 0.20), 0.12, 0.52, None, 0.0),
    "team_color_glow":    ((0.04, 0.22, 0.88), 0.10, 0.22, (0.05, 0.28, 0.98), 1.32),
    "Visor_Amber":        ((1.00, 0.72, 0.28), 0.12, 0.18, (1.00, 0.68, 0.22), 1.95),
    "Amber_Glass":        ((0.72, 0.36, 0.10), 0.14, 0.18, (0.96, 0.46, 0.12), 0.85),
    "Keep_Interior_Dark": ((0.018, 0.022, 0.030), 0.12, 0.82, None, 0.0),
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


# ---------------------------------------------------------------------------
# Modular BMesh Part Assembler (Crisp Flat-Shaded Art Deco Geometry)
# ---------------------------------------------------------------------------


class PartBuilder:
    """Accumulates typed sub-meshes with per-face material tags under one pivot."""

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

    def add_box(
        self,
        center: tuple[float, float, float] | V,
        size: tuple[float, float, float] | V,
        mat: str,
        rot: Matrix | None = None,
        bevel: float = 0.0,
    ) -> None:
        sub = bmesh.new()
        xf = Matrix.Translation(V(center)) @ (rot if rot else Matrix.Identity(4)) @ Matrix.Diagonal((*V(size), 1.0))
        bmesh.ops.create_cube(sub, size=1.0, matrix=xf)
        if bevel > 0.0:
            bmesh.ops.bevel(sub, geom=sub.edges[:], offset=bevel, segments=1, profile=0.5, affect="EDGES")
        self._append_bm(sub, mat)

    def add_span(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        mat: str,
        bevel: float = 0.0,
    ) -> None:
        self.add_box(
            ((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5),
            (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)),
            mat,
            bevel=bevel,
        )

    def add_beam(
        self,
        p0: V,
        p1: V,
        width: float,
        depth: float,
        mat: str,
        side_hint: V | None = None,
        bevel: float = 0.0,
    ) -> None:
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

    def add_cyl(
        self,
        p0: tuple[float, float, float] | V,
        p1: tuple[float, float, float] | V,
        r0: float,
        r1: float | None = None,
        seg: int = 8,
        mat: str = "Recessed_Steel",
        cap: bool = True,
        twist_rad: float = 0.0,
    ) -> None:
        p0, p1 = V(p0), V(p1)
        r1 = r0 if r1 is None else r1
        d = p1 - p0
        if d.length < 1e-6:
            return
        sub = bmesh.new()
        track = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        xf = Matrix.Translation((p0 + p1) * 0.5) @ track @ Matrix.Rotation(twist_rad, 4, "Z")
        bmesh.ops.create_cone(
            sub,
            cap_ends=cap,
            cap_tris=False,
            segments=seg,
            radius1=max(r0, 1e-4),
            radius2=max(r1, 1e-4),
            depth=d.length,
            matrix=xf,
        )
        self._append_bm(sub, mat)

    def add_sphere(
        self,
        center: tuple[float, float, float] | V,
        r: float,
        mat: str,
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
        sub: int = 2,
    ) -> None:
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

    def add_frustum_poly(
        self,
        bot_xy: list[tuple[float, float]],
        top_xy: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
    ) -> None:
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

    def add_frustum_shell(
        self,
        bot_pts: list[tuple[float, float, float] | V],
        top_pts: list[tuple[float, float, float] | V],
        mat: str,
    ) -> None:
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

    def add_extruded_poly_frame(
        self,
        poly_uv: list[tuple[float, float]],
        origin: V,
        right: V,
        up: V,
        outward: V,
        d0: float,
        d1: float,
        mat: str,
    ) -> None:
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

    def add_oct_ring(
        self,
        cx: float,
        cy: float,
        r_in: float,
        r_out: float,
        z0: float,
        z1: float,
        mat: str,
        segs: int = 8,
        rot_deg: float = 22.5,
    ) -> None:
        """Builds a solid closed polygonal ring (for rooftop launch rings & collars)."""
        for i in range(segs):
            a0 = radians(rot_deg + (360.0 / segs) * i)
            a1 = radians(rot_deg + (360.0 / segs) * (i + 1))
            poly = [
                (cx + r_in * cos(a0), cy + r_in * sin(a0)),
                (cx + r_out * cos(a0), cy + r_out * sin(a0)),
                (cx + r_out * cos(a1), cy + r_out * sin(a1)),
                (cx + r_in * cos(a1), cy + r_in * sin(a1)),
            ]
            self.add_prism(poly, z0, z1, mat)

    def build(
        self,
        collection: bpy.types.Collection,
        parent: bpy.types.Object,
        mats: dict[str, bpy.types.Material],
    ) -> bpy.types.Object:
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


# ---------------------------------------------------------------------------
# Reusable Arthurian Art Deco Motifs
# ---------------------------------------------------------------------------


def oct_pts(cx: float, cy: float, r: float, rot_deg: float = 22.5) -> list[tuple[float, float]]:
    return [(cx + r * cos(radians(rot_deg + 45.0 * i)), cy + r * sin(radians(rot_deg + 45.0 * i))) for i in range(8)]


def chamfer_sq(cx: float, cy: float, half: float, cut: float) -> list[tuple[float, float]]:
    return [
        (cx - half + cut, cy - half),
        (cx + half - cut, cy - half),
        (cx + half, cy - half + cut),
        (cx + half, cy + half - cut),
        (cx + half - cut, cy + half),
        (cx - half + cut, cy + half),
        (cx - half, cy + half - cut),
        (cx - half, cy - half + cut),
    ]


def add_starburst_and_sword(
    pb: PartBuilder,
    center: V,
    outward: V,
    up_hint: V,
    scale: float,
    star_mat: str = "Heraldic_Brass",
    sword_mat: str = "Ivory_Trim",
) -> None:
    """Arthurian Art Deco heraldry: crisp 8-point sunburst behind an upright sword."""
    out = outward.normalized()
    right = up_hint.cross(out)
    if right.length < 1e-4:
        right = X.cross(out)
    right.normalize()
    up = out.cross(right).normalized()

    star_pts = []
    for k in range(16):
        ang = k * (pi / 8.0)
        r = (0.165 if (k % 4 == 0) else 0.118) * scale if k % 2 == 0 else 0.036 * scale
        star_pts.append((sin(ang) * r, cos(ang) * r))
    pb.add_extruded_poly_frame(star_pts, center, right, up, out, 0.0, 0.022 * scale, star_mat)

    blade_pts = [
        (-0.016 * scale, -0.055 * scale),
        ( 0.016 * scale, -0.055 * scale),
        ( 0.012 * scale,  0.155 * scale),
        ( 0.000 * scale,  0.195 * scale),
        (-0.012 * scale,  0.155 * scale),
    ]
    pb.add_extruded_poly_frame(blade_pts, center, right, up, out, 0.016 * scale, 0.038 * scale, sword_mat)
    guard_pts = [
        (-0.064 * scale, -0.072 * scale),
        ( 0.064 * scale, -0.072 * scale),
        ( 0.054 * scale, -0.044 * scale),
        (-0.054 * scale, -0.044 * scale),
    ]
    pb.add_extruded_poly_frame(guard_pts, center, right, up, out, 0.014 * scale, 0.042 * scale, star_mat)
    grip_pts = [
        (-0.012 * scale, -0.152 * scale),
        ( 0.012 * scale, -0.152 * scale),
        ( 0.012 * scale, -0.068 * scale),
        (-0.012 * scale, -0.068 * scale),
    ]
    pb.add_extruded_poly_frame(grip_pts, center, right, up, out, 0.016 * scale, 0.034 * scale, star_mat)
    pommel_pts = [
        (-0.024 * scale, -0.175 * scale),
        ( 0.000 * scale, -0.192 * scale),
        ( 0.024 * scale, -0.175 * scale),
        ( 0.016 * scale, -0.148 * scale),
        (-0.016 * scale, -0.148 * scale),
    ]
    pb.add_extruded_poly_frame(pommel_pts, center, right, up, out, 0.016 * scale, 0.038 * scale, star_mat)


def add_deco_wing_pair(
    pb: PartBuilder,
    center: V,
    right: V,
    up: V,
    outward: V,
    span: float = 1.95,
    height: float = 0.88,
    depth: float = 0.14,
    tiers: int = 4,
    sweep_up: float = 0.34,
) -> None:
    """Signature illuminated Art Deco Dragon Wings: cascading gold pinion ribs framing team_color_glow feathers."""
    out = outward.normalized()
    r_ax = right.normalized()
    u_ax = up.normalized()

    # Central faceted sunburst wing-boss medallion
    boss_oct = [(cos(radians(22.5 + 45 * i)) * 0.28, sin(radians(22.5 + 45 * i)) * 0.28) for i in range(8)]
    boss_in = [(cos(radians(22.5 + 45 * i)) * 0.16, sin(radians(22.5 + 45 * i)) * 0.16) for i in range(8)]
    pb.add_extruded_poly_frame(boss_oct, center, r_ax, u_ax, out, 0.0, depth * 1.15, "Heraldic_Brass")
    pb.add_extruded_poly_frame(boss_in, center, r_ax, u_ax, out, depth * 0.9, depth * 1.45, "team_color_glow")

    # Left & Right cascading stepped Art Deco pinion tiers
    for side in (-1.0, 1.0):
        for i in range(tiers):
            frac = i / max(1, tiers - 1)
            u_in = side * (0.20 + 0.06 * i)
            u_out = side * (span * (1.00 - 0.14 * i))
            v_top_in = height * (0.44 - 0.22 * i)
            v_bot_in = v_top_in - height * 0.18
            rise = sweep_up * (1.0 - 0.16 * i)
            v_tip = v_top_in + rise
            v_tip_bot = v_bot_in + rise * 0.65

            # Glowing team_color_glow membrane feather
            glow_uv = [
                (u_in, v_bot_in),
                (u_out * 0.96, v_tip_bot),
                (u_out, v_tip - 0.04),
                (u_in, v_top_in - 0.03),
            ]
            if side < 0:
                glow_uv.reverse()
            pb.add_extruded_poly_frame(glow_uv, center, r_ax, u_ax, out, 0.01, depth * 0.72, "team_color_glow")

            # Raised brushed-gold Art Deco pinion spine along the upper edge of each tier
            rib_h = 0.068 - 0.008 * i
            rib_uv = [
                (u_in - side * 0.02, v_top_in - rib_h * 0.5),
                (u_out + side * 0.08, v_tip - rib_h * 0.25),
                (u_out + side * 0.14, v_tip + rib_h * 0.55),
                (u_in - side * 0.02, v_top_in + rib_h * 0.65),
            ]
            if side < 0:
                rib_uv.reverse()
            pb.add_extruded_poly_frame(rib_uv, center, r_ax, u_ax, out, 0.0, depth * (1.12 - 0.08 * frac), "Heraldic_Brass")


# ---------------------------------------------------------------------------
# 1. Stepped Ziggurat Base Plinth & Approach Ramp
# ---------------------------------------------------------------------------


def build_plinth(col, root, mats) -> bpy.types.Object:
    pb = PartBuilder("plinth", (0.0, 0.0, 0.0))

    # Main chamfered obsidian + pearl-ivory stepped foundation (cut out at front vestibule)
    for half, cut, z0, z1, mat in (
        (4.36, 0.72, 0.00, 0.24, "Obsidian_Dark"),
        (4.18, 0.64, 0.24, 0.42, "Recessed_Steel"),
        (4.06, 0.58, 0.42, 0.48, "Heraldic_Brass"),
    ):
        pb.add_span(-half, half, -1.65, half, z0, z1, mat, bevel=0.015)
        for x0, x1 in ((-half, -1.32), (1.32, half)):
            pb.add_span(x0, x1, -half, -1.65, z0, z1, mat, bevel=0.014)

    # Four octagonal stepped foundation pads under the 4 Art Deco corner pylons
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx, cy = sx * 3.54, sy * 3.54
            pb.add_prism(oct_pts(cx, cy, 1.20), 0.00, 0.26, "Obsidian_Dark")
            pb.add_prism(oct_pts(cx, cy, 1.11), 0.26, 0.46, "Recessed_Steel")
            pb.add_prism(oct_pts(cx, cy, 1.05), 0.46, 0.54, "Heraldic_Brass")

    # Grand Sally-Port Armored Approach Ramp (-Y, strictly Y >= -4.84)
    pb.add_span(-1.86, 1.86, -4.56, -3.55, 0.00, 0.22, "Obsidian_Dark", bevel=0.02)
    pb.add_span(-1.42, 1.42, -4.52, -1.95, 0.16, 0.26, "Recessed_Steel", bevel=0.012)
    # Tapered front entry ramp from Y = -4.84 up to -4.48
    pb.add_frustum_shell(
        [V((-1.46, -4.84, 0.00)), V((1.46, -4.84, 0.00)), V((1.46, -4.48, 0.00)), V((-1.46, -4.48, 0.00))],
        [V((-1.46, -4.84, 0.05)), V((1.46, -4.84, 0.05)), V((1.46, -4.48, 0.24)), V((-1.46, -4.48, 0.24))],
        "Recessed_Steel",
    )
    # Armored chevron deck plates + brushed-gold inlaid entry runners
    for i in range(9):
        y = -4.44 + i * 0.26
        pb.add_span(-1.14, 1.14, y, y + 0.22, 0.25, 0.285, "Ivory_Armor" if i % 2 == 0 else "Recessed_Steel", bevel=0.005)
    for sx in (-1.0, 1.0):
        pb.add_span(sx * 1.18 - 0.05, sx * 1.18 + 0.05, -4.50, -1.95, 0.26, 0.31, "Heraldic_Brass")
        # Low Art Deco approach bollard lights flanking the ramp
        pb.add_box((sx * 1.66, -4.62, 0.28), (0.24, 0.24, 0.56), "Obsidian_Dark", bevel=0.015)
        pb.add_box((sx * 1.66, -4.62, 0.56), (0.20, 0.20, 0.08), "Heraldic_Brass")
        pb.add_box((sx * 1.66, -4.62, 0.65), (0.14, 0.14, 0.12), "team_color_glow")

    # Receiving Bay foundation pad (-X side, X >= -4.84)
    pb.add_span(-4.84, -3.55, -2.28, 2.28, 0.00, 0.20, "Obsidian_Dark", bevel=0.02)
    pb.add_span(-4.76, -3.58, -2.18, 2.18, 0.20, 0.29, "Ivory_Armor", bevel=0.015)
    pb.add_span(-4.79, -4.71, -2.02, 2.02, 0.28, 0.32, "Visor_Amber")

    return pb.build(col, root, mats)


# ---------------------------------------------------------------------------
# 2. Four Stepped Art Deco Monolith Corner Pylons
# ---------------------------------------------------------------------------


def build_corner_tower(col, root, mats, name: str, sx: float, sy: float) -> bpy.types.Object:
    cx, cy = sx * 3.54, sy * 3.54
    pb = PartBuilder(name, (cx, cy, 0.0))

    # Tier 1: Lower obsidian & brushed-gold armored base (0.48..1.25)
    pb.add_frustum_poly(oct_pts(cx, cy, 1.04), oct_pts(cx, cy, 0.96), 0.48, 1.25, "Recessed_Steel")
    pb.add_prism(oct_pts(cx, cy, 0.99), 1.22, 1.32, "Heraldic_Brass")

    # Tier 2: Main Pearl-Ivory tapered Art Deco monolith shaft (1.30..3.95)
    pb.add_frustum_poly(oct_pts(cx, cy, 0.94), oct_pts(cx, cy, 0.86), 1.30, 3.95, "Ivory_Armor")
    pb.add_prism(oct_pts(cx, cy, 0.91), 3.92, 4.06, "Heraldic_Brass")

    # Tier 3: Setback Neutral Obsidian & Team-Color crown drum (4.06..5.35)
    pb.add_frustum_poly(oct_pts(cx, cy, 0.83), oct_pts(cx, cy, 0.76), 4.06, 5.35, "Obsidian_Roof")
    pb.add_prism(oct_pts(cx, cy, 0.81), 5.32, 5.46, "Heraldic_Brass")

    # Tier 4: Chrysler-Deco stepped pearl-ivory & team-colored crown turret (5.46..6.42)
    pb.add_frustum_poly(oct_pts(cx, cy, 0.72), oct_pts(cx, cy, 0.54), 5.46, 6.08, "Ivory_Trim")
    pb.add_frustum_poly(oct_pts(cx, cy, 0.57), oct_pts(cx, cy, 0.34), 6.08, 6.40, "team_color")
    pb.add_cyl((cx, cy, 6.38), (cx, cy, 6.62), 0.24, 0.08, seg=8, mat="Heraldic_Brass")
    pb.add_cyl((cx, cy, 6.58), (cx, cy, 6.78), 0.11, 0.02, seg=8, mat="team_color_glow")

    # Vertical Art Deco brushed-gold fluted speed-ribs + recessed team_color_glow light channels
    # Place ribs along all 8 octagonal faces, accentuating outward-facing faces
    out_dir = V((sx, sy, 0.0)).normalized()
    for i in range(8):
        ang = radians(45.0 * i)
        nrm = V((cos(ang), sin(ang), 0.0))
        tan = V((-sin(ang), cos(ang), 0.0))
        dot_out = nrm.dot(out_dir)

        # Tall vertical brushed-gold Art Deco buttress fin on outer 5 faces
        if dot_out > -0.15:
            fin_r0, fin_r1 = 0.97, 0.88
            p_bot = V((cx, cy, 0.54)) + nrm * fin_r0
            p_top = V((cx, cy, 5.95)) + nrm * (fin_r1 - 0.16)
            # Stepped twin vertical gold ribs framing the face
            for s in (-1.0, 1.0):
                pb.add_beam(
                    V((cx, cy, 0.60)) + nrm * 0.95 + tan * (s * 0.21),
                    V((cx, cy, 4.02)) + nrm * 0.88 + tan * (s * 0.19),
                    0.075, 0.11, "Heraldic_Brass", side_hint=tan,
                )
            # Crown spirelet fin projecting upward past the tier-4 shoulder
            pb.add_beam(
                V((cx, cy, 5.20)) + nrm * 0.77,
                V((cx, cy, 6.46)) + nrm * 0.54,
                0.11, 0.14, "Heraldic_Brass", side_hint=tan,
            )

        # Outward diagonal chamfer: bold glowing vertical Art Deco team_color_glow light-flute!
        if dot_out > 0.85:
            pb.add_beam(
                V((cx, cy, 1.38)) + nrm * 0.93,
                V((cx, cy, 3.88)) + nrm * 0.86,
                0.18, 0.08, "team_color_glow", side_hint=tan,
            )
            pb.add_beam(
                V((cx, cy, 4.18)) + nrm * 0.82,
                V((cx, cy, 5.22)) + nrm * 0.76,
                0.15, 0.08, "team_color_glow", side_hint=tan,
            )
        elif dot_out > 0.45:
            # Side-outward faces get tall narrow warm amber Deco lancet windows
            pb.add_beam(
                V((cx, cy, 1.70)) + nrm * 0.92,
                V((cx, cy, 3.62)) + nrm * 0.86,
                0.16, 0.07, "Amber_Glass", side_hint=tan,
            )
            pb.add_beam(
                V((cx, cy, 2.05)) + nrm * 0.935,
                V((cx, cy, 3.25)) + nrm * 0.88,
                0.08, 0.04, "Visor_Amber", side_hint=tan,
            )
            # Upper drum team enamel accent plaque
            pb.add_beam(
                V((cx, cy, 4.24)) + nrm * 0.81,
                V((cx, cy, 5.16)) + nrm * 0.76,
                0.24, 0.07, "team_color", side_hint=tan,
            )

    return pb.build(col, root, mats)


# ---------------------------------------------------------------------------
# 3. Monolithic Solid Bastion Core Walls & Illuminated Deco Dragon Wings
# ---------------------------------------------------------------------------


def build_bastion_walls(col, root, mats) -> bpy.types.Object:
    pb = PartBuilder("bastion_walls", (0.0, 0.0, 0.0))

    # Main solid monolithic citadel core (hollowed at front vestibule Y < -1.75)
    # Obsidian lower armor belt (0.45..1.18)
    pb.add_span(-3.76, 3.76, -1.85, 3.76, 0.45, 1.18, "Recessed_Steel", bevel=0.015)
    for x0, x1 in ((-3.76, -1.32), (1.32, 3.76)):
        pb.add_span(x0, x1, -3.76, -1.85, 0.45, 1.18, "Recessed_Steel", bevel=0.015)

    # Pearl-ivory monolithic upper bastion walls (1.16..4.28)
    pb.add_span(-3.66, 3.66, -1.85, 3.66, 1.16, 4.28, "Ivory_Armor", bevel=0.018)
    for x0, x1 in ((-3.66, -1.32), (1.32, 3.66)):
        pb.add_span(x0, x1, -3.66, -1.85, 1.16, 4.28, "Ivory_Armor", bevel=0.018)
    # Front lintel wall spanning above the sally-port vestibule
    pb.add_span(-1.38, 1.38, -3.66, -1.85, 3.05, 4.28, "Ivory_Armor", bevel=0.015)

    # Brushed-gold horizontal Art Deco stepped belt & upper cornice frieze
    pb.add_span(-3.82, 3.82, -3.82, 3.82, 4.26, 4.46, "Heraldic_Brass", bevel=0.015)
    pb.add_span(-3.74, 3.74, -3.74, 3.74, 4.46, 4.62, "Obsidian_Dark", bevel=0.01)

    # Rhythmic Art Deco vertical brushed-gold fluted pilasters along +X, +Y, and upper -X
    for along in (-2.20, -1.35, -0.50, 0.50, 1.35, 2.20):
        # East (+X) pilasters
        pb.add_box((3.72, along, 2.72), (0.16, 0.16, 3.12), "Heraldic_Brass", bevel=0.01)
        # Rear (+Y) pilasters
        pb.add_box((along, 3.72, 2.72), (0.16, 0.16, 3.12), "Heraldic_Brass", bevel=0.01)
        # West (-X) upper pilasters above the logistics canopy
        pb.add_box((-3.72, along, 3.55), (0.16, 0.16, 1.48), "Heraldic_Brass", bevel=0.01)

    # Cathedral-Deco recessed tall lancet windows on East (+X) & Rear (+Y) flanks
    for along in (-1.78, 0.0, 1.78):
        # East (+X)
        pb.add_box((3.69, along, 2.52), (0.10, 0.42, 1.92), "Obsidian_Dark")
        pb.add_box((3.72, along, 2.52), (0.06, 0.28, 1.74), "Amber_Glass")
        pb.add_box((3.74, along, 2.60), (0.04, 0.14, 1.15), "Visor_Amber")
        # Rear (+Y)
        pb.add_box((along, 3.69, 2.52), (0.42, 0.10, 1.92), "Obsidian_Dark")
        pb.add_box((along, 3.72, 2.52), (0.28, 0.06, 1.74), "Amber_Glass")
        pb.add_box((along, 3.74, 2.60), (0.14, 0.04, 1.15), "Visor_Amber")

    # Signature Illuminated Art Deco Dragon Wing Reliefs mounted across East (+X) & Rear (+Y) upper friezes!
    add_deco_wing_pair(pb, V((3.74, 0.0, 3.62)), Y, Z, X, span=1.82, height=0.76, depth=0.14, tiers=4, sweep_up=0.28)
    add_deco_wing_pair(pb, V((0.0, 3.74, 3.62)), -X, Z, Y, span=2.05, height=0.80, depth=0.14, tiers=4, sweep_up=0.30)
    # Matching illuminated wing relief above the West (-X) receiving bay canopy
    add_deco_wing_pair(pb, V((-3.74, 0.0, 3.68)), -Y, Z, -X, span=1.90, height=0.70, depth=0.13, tiers=3, sweep_up=0.25)

    # Clerestory recessed glowing team-color speed slits along upper cornice
    for along in (-1.8, -0.9, 0.0, 0.9, 1.8):
        pb.add_box((3.76, along, 4.54), (0.06, 0.46, 0.09), "team_color_glow")
        pb.add_box((-3.76, along, 4.54), (0.06, 0.46, 0.09), "team_color_glow")
        pb.add_box((along, 3.76, 4.54), (0.46, 0.06, 0.09), "team_color_glow")

    return pb.build(col, root, mats)


# ---------------------------------------------------------------------------
# 4. Grand Art Deco Triumphal Gatehouse, Blast Portcullis & Hearth Vestibule
# ---------------------------------------------------------------------------


def build_gatehouse(col, root, mats):
    gf = PartBuilder("gatehouse_frame", (0.0, -4.05, 0.0))

    # Flanking stepped Art Deco monumental gate pylons (X = +-1.32..+-2.34, Y = -4.64..-3.55)
    for sx in (-1.0, 1.0):
        # Inner obsidian & brass portal cheek
        gf.add_span(sx * 1.30, sx * 1.62, -4.48, -3.55, 0.24, 3.75, "Recessed_Steel", bevel=0.015)
        # Main pearl-ivory stepped Art Deco gate pier
        gf.add_span(sx * 1.56, sx * 2.26, -4.62, -3.55, 0.22, 4.95, "Ivory_Armor", bevel=0.02)
        # Stepped outer Art Deco buttress wing-fin
        gf.add_span(sx * 2.18, sx * 2.46, -4.42, -3.58, 0.24, 4.15, "Recessed_Steel", bevel=0.015)
        # Vertical brushed-gold speed-flutes on front face of each gate pier
        for dx in (1.68, 1.90, 2.12):
            gf.add_box((sx * dx, -4.64, 2.65), (0.075, 0.09, 4.60), "Heraldic_Brass")
        # Illuminated vertical team_color_glow light slit recessed inside each gate pier
        gf.add_box((sx * 1.79, -4.63, 2.55), (0.09, 0.05, 3.75), "team_color_glow")
        # Stepped gold Chrysler-Deco pylon caps
        gf.add_span(sx * 1.52, sx * 2.30, -4.68, -3.52, 4.92, 5.12, "Heraldic_Brass", bevel=0.015)
        gf.add_span(sx * 1.64, sx * 2.16, -4.58, -3.60, 5.12, 5.56, "Ivory_Trim", bevel=0.015)
        gf.add_span(sx * 1.76, sx * 2.04, -4.52, -3.66, 5.56, 5.88, "Heraldic_Brass", bevel=0.012)

    # 4 Concentric Stepped Art Deco Pointed Chevron Arches crowning the Sally-Port!
    # Builds a futuristic cathedral-Deco stepped vault from Z = 2.80 up to Z = 5.95
    arch_tiers = [
        (1.38, 2.86, 3.68, -4.44, -3.55, "Obsidian_Dark"),
        (1.66, 3.22, 4.30, -4.56, -3.55, "Heraldic_Brass"),
        (1.94, 3.64, 4.92, -4.64, -3.55, "Ivory_Armor"),
        (2.14, 4.12, 5.58, -4.52, -3.55, "Obsidian_Roof"),
    ]
    for half_w, z_side, z_peak, y0, y1, mat in arch_tiers:
        # Left & right angled chevron arch lintels meeting at a crisp Art Deco apex
        for sx in (-1.0, 1.0):
            p_out = V((sx * half_w, (y0 + y1) * 0.5, z_side))
            p_top = V((0.0, (y0 + y1) * 0.5, z_peak))
            gf.add_beam(p_out, p_top, abs(y1 - y0), 0.34, mat, side_hint=Y, bevel=0.012)

    # Solid triangular Art Deco pediment tympanum behind the stepped arches (Z = 3.15..5.65)
    tymp_uv = [(-1.88, 3.12), (1.88, 3.12), (1.55, 4.40), (0.0, 5.58), (-1.55, 4.40)]
    gf.add_extruded_poly_frame(tymp_uv, V((0.0, -3.60, 0.0)), -X, Z, -Y, 0.0, 0.90, "Obsidian_Dark")
    # Gilded Art Deco cathedral fanlight transom above the portcullis (Z = 3.04..3.82)
    gf.add_span(-1.26, 1.26, -4.44, -4.28, 3.00, 3.14, "Heraldic_Brass", bevel=0.01)
    for fx in (-0.96, -0.64, -0.32, 0.0, 0.32, 0.64, 0.96):
        h_fan = 0.78 - abs(fx) * 0.42
        gf.add_box((fx, -4.46, 3.12 + h_fan * 0.5), (0.14, 0.06, h_fan), "Amber_Glass")
        gf.add_box((fx + 0.16 if fx < 0.9 else fx - 0.16, -4.48, 3.12 + h_fan * 0.5), (0.045, 0.08, h_fan + 0.04), "Heraldic_Brass")

    # Stepped Chrysler-Deco Sunburst Crown Finial rising cleanly at the gatehouse apex (Z = 5.40..6.48)
    gf.add_box((0.0, -4.48, 5.75), (0.82, 0.34, 0.65), "Ivory_Trim", bevel=0.015)
    gf.add_box((0.0, -4.50, 6.18), (0.44, 0.28, 0.42), "Heraldic_Brass", bevel=0.012)
    gf.add_box((0.0, -4.52, 6.46), (0.18, 0.20, 0.28), "team_color_glow", bevel=0.008)

    # Radiant 7-ray Art Deco Sunburst fan behind the central heraldic escutcheon
    for k in range(-3, 4):
        ang = radians(k * 16.0)
        ray_len = 0.88 - abs(k) * 0.11
        p0 = V((0.0, -4.54, 4.25))
        p1 = p0 + V((sin(ang) * ray_len, 0.0, cos(ang) * ray_len))
        gf.add_beam(p0, p1, 0.06, 0.075, "Heraldic_Brass" if k % 2 == 0 else "team_color_glow", side_hint=-Y)

    # Signature Swept Illuminated Art Deco Dragon Wings flanking the grand gatehouse pediment!
    add_deco_wing_pair(gf, V((0.0, -4.52, 4.55)), -X, Z, -Y, span=2.45, height=0.92, depth=0.16, tiers=4, sweep_up=0.42)

    # Central Sovereign Escutcheon Shield + Upright Sword & 8-Point Starburst on the Gatehouse
    shield_uv = [(-0.48, 0.48), (0.48, 0.48), (0.44, -0.14), (0.0, -0.58), (-0.44, -0.14)]
    shield_in = [(-0.40, 0.40), (0.40, 0.40), (0.36, -0.10), (0.0, -0.48), (-0.36, -0.10)]
    gf.add_extruded_poly_frame(shield_uv, V((0.0, -4.56, 4.46)), -X, Z, -Y, 0.0, 0.12, "Heraldic_Brass")
    gf.add_extruded_poly_frame(shield_in, V((0.0, -4.58, 4.46)), -X, Z, -Y, 0.08, 0.16, "team_color")
    add_starburst_and_sword(gf, V((0.0, -4.74, 4.44)), -Y, Z, scale=1.95, star_mat="Heraldic_Brass", sword_mat="Ivory_Trim")

    gf_obj = gf.build(col, root, mats)

    # Sliding Art Deco Chevron Blast Portcullis (child of gatehouse_frame; pivot at Y = -4.22, Z = 2.95)
    # Closed bottom = Z 0.24 (< 0.5); during Train lifts +1.62m & telescopes so open bottom > 1.85m (> 1.73m spec!)
    pc = PartBuilder("portcullis", (0.0, -4.22, 2.95))
    # Heavy brushed-gold & obsidian outer gate rails
    for zz in (2.88, 2.24, 1.60, 0.96, 0.36):
        pc.add_span(-1.24, 1.24, -4.28, -4.16, zz - 0.05, zz + 0.05, "Recessed_Steel", bevel=0.008)
        pc.add_span(-1.18, 1.18, -4.29, -4.25, zz - 0.025, zz + 0.025, "Heraldic_Brass")
    # 7 vertical Art Deco fluted spears + pointed diamond tips
    for bx in (-1.08, -0.72, -0.36, 0.0, 0.36, 0.72, 1.08):
        top_z = 2.90 if abs(bx) < 0.78 else 2.72
        pc.add_span(bx - 0.042, bx + 0.042, -4.27, -4.17, 0.30, top_z, "Recessed_Steel", bevel=0.008)
        pc.add_cyl((bx, -4.22, 0.30), (bx, -4.22, 0.16), 0.048, 0.006, seg=6, mat="Heraldic_Brass")
    # Stepped Art Deco gold chevron brace across the center of the blast portcullis
    for sx in (-1.0, 1.0):
        pc.add_beam(V((0.0, -4.26, 2.38)), V((sx * 1.05, -4.26, 1.32)), 0.09, 0.08, "Heraldic_Brass", side_hint=-Y)
        pc.add_beam(V((0.0, -4.26, 1.78)), V((sx * 0.85, -4.26, 0.92)), 0.07, 0.07, "Heraldic_Brass", side_hint=-Y)
    # Glowing team-color Deco diamond lock seal at gate center
    dia_uv = [(0.0, 0.24), (0.18, 0.0), (0.0, -0.24), (-0.18, 0.0)]
    pc.add_extruded_poly_frame(dia_uv, V((0.0, -4.28, 1.62)), -X, Z, -Y, 0.0, 0.06, "Heraldic_Brass")
    dia_in = [(0.0, 0.14), (0.10, 0.0), (0.0, -0.14), (-0.10, 0.0)]
    pc.add_extruded_poly_frame(dia_in, V((0.0, -4.32, 1.62)), -X, Z, -Y, 0.0, 0.04, "team_color_glow")
    pc_obj = pc.build(col, gf_obj, mats)

    # Vaulted Warm Sovereign Hearth Vestibule Glow (visible behind portcullis, flares during Train)
    hg = PartBuilder("gate_hearth_glow", (0.0, -2.55, 1.35))
    hg.add_span(-1.26, 1.26, -1.96, -1.86, 0.28, 3.04, "Obsidian_Dark")
    for x in (-0.98, -0.62, -0.26, 0.26, 0.62, 0.98):
        hg.add_box((x, -2.00, 1.66), (0.20, 0.07, 1.90), "Amber_Glass", bevel=0.015)
        hg.add_box((x, -2.04, 1.72), (0.11, 0.03, 1.25), "Visor_Amber", bevel=0.008)
    for sx in (-1.0, 1.0):
        hg.add_box((sx * 1.05, -2.92, 0.30), (0.055, 1.65, 0.04), "Visor_Amber")
    hg.add_box((0.0, -2.62, 0.26), (2.48, 2.52, 0.08), "Recessed_Steel", bevel=0.008)
    hg_obj = hg.build(col, gf_obj, mats)

    return gf_obj, pc_obj, hg_obj


# ---------------------------------------------------------------------------
# 5. Cantilevered Art Deco Logistics Receiving Bay & Geometric Lantern (-X)
# ---------------------------------------------------------------------------


def build_receiving_bay(col, root, mats) -> tuple[bpy.types.Object, bpy.types.Object]:
    rb = PartBuilder("receiving_bay", (-4.18, 0.0, 0.0))

    # Cantilevered sloped Neutral Obsidian-Slate & Brushed Gold Art Deco Canopy (Z = 2.68..3.15, X = -4.84..-3.62)
    rb.add_frustum_shell(
        [V((-4.84, -2.18, 2.62)), V((-3.62, -2.18, 3.06)), V((-3.62, 2.18, 3.06)), V((-4.84, 2.18, 2.62))],
        [V((-4.84, -2.18, 2.74)), V((-3.62, -2.18, 3.20)), V((-3.62, 2.18, 3.20)), V((-4.84, 2.18, 2.74))],
        "Obsidian_Roof",
    )
    # Brushed-gold Art Deco fascia trim, illuminated team-color canopy bar & stepped awning ribs
    rb.add_span(-4.86, -4.74, -2.22, 2.22, 2.58, 2.78, "Heraldic_Brass", bevel=0.012)
    rb.add_span(-4.88, -4.83, -1.78, 1.78, 2.64, 2.72, "team_color_glow")
    for y_rib in (-2.05, -1.02, 0.0, 1.02, 2.05):
        rb.add_beam(V((-4.84, y_rib, 2.74)), V((-3.62, y_rib, 3.22)), 0.12, 0.09, "Heraldic_Brass", side_hint=Y)
    # Sleek cantilevered diagonal support struts (no rustic timber posts!)
    for sy in (-1.0, 1.0):
        rb.add_beam(V((-3.66, sy * 1.98, 1.45)), V((-4.66, sy * 1.98, 2.64)), 0.14, 0.18, "Recessed_Steel", side_hint=Y)
        rb.add_beam(V((-3.66, sy * 1.98, 1.62)), V((-4.52, sy * 1.98, 2.64)), 0.07, 0.08, "Heraldic_Brass", side_hint=Y)
        # Sleek armored corner bumper bollards on the dock edge
        rb.add_box((-4.66, sy * 2.06, 0.62), (0.24, 0.24, 0.68), "Obsidian_Dark", bevel=0.015)
        rb.add_box((-4.66, sy * 2.06, 0.98), (0.20, 0.20, 0.08), "Heraldic_Brass")

    # High-Tech Arthurian Armored Supply Canisters & Crates (neutral ivory/gold/amber — zero cyan clash!)
    def add_armored_crate(cx: float, cy: float, cz: float, sz: float, yaw_deg: float = 0.0, glow_mat: str = "Visor_Amber") -> None:
        r = Matrix.Rotation(radians(yaw_deg), 4, "Z")
        rb.add_box((cx, cy, cz + sz * 0.5), (sz, sz, sz), "Ivory_Armor", rot=r, bevel=0.025)
        rb.add_box((cx, cy, cz + sz * 0.5), (sz + 0.02, sz * 0.24, sz * 0.94), "Recessed_Steel", rot=r)
        rb.add_box((cx, cy, cz + sz * 0.5), (sz * 0.24, sz + 0.02, sz * 0.94), "Heraldic_Brass", rot=r)
        rb.add_box((cx, cy, cz + sz * 0.72), (sz + 0.03, sz * 0.52, sz * 0.09), glow_mat, rot=r)

    add_armored_crate(-4.20, -1.36, 0.29, 0.58, 4.0, "Visor_Amber")
    add_armored_crate(-4.22, -0.70, 0.29, 0.54, -7.0, "team_color_glow")
    add_armored_crate(-4.20, -1.08, 0.87, 0.44, 11.0, "Visor_Amber")

    # Armored octagonal energy/grain cylinders on the north dock half
    for cx, cy, h, glow in (
        (-4.18, 0.92, 0.84, "Visor_Amber"),
        (-4.32, 1.46, 0.76, "Visor_Amber"),
        (-3.98, 1.54, 0.68, "team_color_glow"),
    ):
        rb.add_cyl((cx, cy, 0.29), (cx, cy, 0.29 + h), 0.22, 0.20, seg=8, mat="Recessed_Steel")
        rb.add_cyl((cx, cy, 0.29 + h * 0.25), (cx, cy, 0.29 + h * 0.36), 0.23, 0.23, seg=8, mat="Heraldic_Brass")
        rb.add_cyl((cx, cy, 0.29 + h * 0.70), (cx, cy, 0.29 + h * 0.82), 0.225, 0.225, seg=8, mat=glow)
        rb.add_cyl((cx, cy, 0.29 + h), (cx, cy, 0.29 + h + 0.06), 0.18, 0.12, seg=8, mat="Heraldic_Brass")

    rb_obj = rb.build(col, root, mats)

    # Faceted Art Deco Geometric Hanging Beacon Lantern (child of receiving_bay)
    bl = PartBuilder("bay_lantern", (-4.52, 0.0, 2.66))
    bl.add_cyl((-4.52, 0.0, 2.66), (-4.52, 0.0, 2.46), 0.022, 0.022, seg=6, mat="Heraldic_Brass")
    bl.add_cyl((-4.52, 0.0, 2.46), (-4.52, 0.0, 2.34), 0.14, 0.05, seg=8, mat="Heraldic_Brass")
    bl.add_cyl((-4.52, 0.0, 2.34), (-4.52, 0.0, 2.08), 0.10, 0.08, seg=8, mat="Visor_Amber")
    bl.add_cyl((-4.52, 0.0, 2.08), (-4.52, 0.0, 1.98), 0.12, 0.04, seg=8, mat="Heraldic_Brass")
    bl_obj = bl.build(col, rb_obj, mats)

    return rb_obj, bl_obj


# ---------------------------------------------------------------------------
# 6. Stepped Ziggurat Royal-Enamel Armor Roof & Heraldic Art Deco Pennants
# ---------------------------------------------------------------------------


def build_roof_and_banners(col, root, mats) -> tuple[bpy.types.Object, list[bpy.types.Object]]:
    rf = PartBuilder("roof", (0.0, 0.0, 4.55))

    # Tier 1: Lower Faceted Stepped Neutral Obsidian-Slate Mansard Slope (4.55..5.88)
    rf.add_frustum_poly(chamfer_sq(0.0, 0.0, 3.84, 0.62), chamfer_sq(0.0, 0.0, 2.86, 0.56), 4.55, 5.88, "Obsidian_Roof")
    # Mid-roof Art Deco stepped setback collar: brushed gold + pearl ivory + bold glowing team-color clerestory band!
    rf.add_prism(chamfer_sq(0.0, 0.0, 2.96, 0.58), 5.86, 6.00, "Heraldic_Brass")
    rf.add_prism(chamfer_sq(0.0, 0.0, 2.86, 0.56), 6.00, 6.18, "Ivory_Trim")
    for side in (-1.0, 1.0):
        for along in (-1.50, -0.50, 0.50, 1.50):
            rf.add_box((along, side * 2.88, 6.09), (0.72, 0.08, 0.12), "team_color_glow")
            rf.add_box((side * 2.88, along, 6.09), (0.08, 0.72, 0.12), "team_color_glow")

    # Tier 2: Upper Faceted Neutral Obsidian-Slate Ziggurat Slope ascending to Sky-Dock (6.16..7.00)
    rf.add_frustum_poly(chamfer_sq(0.0, 0.0, 2.86, 0.56), chamfer_sq(0.0, 0.0, 2.08, 0.58), 6.16, 7.00, "Obsidian_Roof")
    rf.add_prism(chamfer_sq(0.0, 0.0, 2.16, 0.60), 6.92, 7.04, "Heraldic_Brass")

    # Bold Top-Down Team-Color Art Deco Chevron & Sunburst Inlays on ALL 4 Roof Slopes!
    # Gives instant Player/Enemy ownership readability from high RTS camera zoom with zero color clash.
    for rot_deg in (0.0, 90.0, 180.0, 270.0):
        a = radians(rot_deg)
        out_h = V((sin(a), -cos(a), 0.0))  # Cardinal outward horizontal dir (0 deg -> -Y front)
        right = V((cos(a), sin(a), 0.0))

        # Lower slope (r: 3.84 -> 2.86, z: 4.55 -> 5.88)
        lo_up = (V((0.0, 0.0, 5.88 - 4.55)) - out_h * (3.84 - 2.86)).normalized()
        lo_nrm = right.cross(lo_up).normalized()
        if lo_nrm.dot(out_h) < 0:
            lo_nrm = -lo_nrm
        lo_center = out_h * 3.35 + Z * 5.215
        # Recessed gold-bordered team_color enamel panel spanning the center of each lower slope
        lo_frame = [(-1.42, -0.62), (1.42, -0.62), (1.16, 0.62), (-1.16, 0.62)]
        lo_team = [(-1.30, -0.52), (1.30, -0.52), (1.06, 0.52), (-1.06, 0.52)]
        rf.add_extruded_poly_frame(lo_frame, lo_center, right, lo_up, lo_nrm, -0.02, 0.055, "Heraldic_Brass")
        rf.add_extruded_poly_frame(lo_team, lo_center, right, lo_up, lo_nrm, 0.02, 0.085, "team_color")
        # Twin sweeping Art Deco illuminated team_color_glow chevrons converging upward!
        for dv, hw in ((-0.16, 1.06), (0.18, 0.88)):
            for sx in (-1.0, 1.0):
                p_bot = lo_center + right * (sx * hw) + lo_up * (dv - 0.24) + lo_nrm * 0.095
                p_top = lo_center + lo_up * (dv + 0.16) + lo_nrm * 0.095
                rf.add_beam(p_bot, p_top, 0.095, 0.045, "team_color_glow", side_hint=lo_nrm)
                rf.add_beam(p_bot + lo_up * 0.08, p_top + lo_up * 0.08, 0.048, 0.055, "Heraldic_Brass", side_hint=lo_nrm)

        # Upper slope (r: 2.86 -> 2.08, z: 6.16 -> 7.00)
        hi_up = (V((0.0, 0.0, 7.00 - 6.16)) - out_h * (2.86 - 2.08)).normalized()
        hi_nrm = right.cross(hi_up).normalized()
        if hi_nrm.dot(out_h) < 0:
            hi_nrm = -hi_nrm
        hi_center = out_h * 2.47 + Z * 6.58
        hi_frame = [(-1.04, -0.42), (1.04, -0.42), (0.82, 0.42), (-0.82, 0.42)]
        hi_team = [(-0.92, -0.34), (0.92, -0.34), (0.72, 0.34), (-0.72, 0.34)]
        rf.add_extruded_poly_frame(hi_frame, hi_center, right, hi_up, hi_nrm, -0.02, 0.055, "Heraldic_Brass")
        rf.add_extruded_poly_frame(hi_team, hi_center, right, hi_up, hi_nrm, 0.02, 0.085, "team_color")
        for sx in (-1.0, 1.0):
            p_bot = hi_center + right * (sx * 0.72) - hi_up * 0.20 + hi_nrm * 0.095
            p_top = hi_center + hi_up * 0.18 + hi_nrm * 0.095
            rf.add_beam(p_bot, p_top, 0.09, 0.045, "team_color_glow", side_hint=hi_nrm)

    # Sculpted Radial Brushed-Gold Art Deco Corner Buttress Ribs climbing both roof tiers!
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            rf.add_beam(V((sx * 3.55, sy * 3.55, 4.58)), V((sx * 2.60, sy * 2.60, 5.95)), 0.24, 0.22, "Heraldic_Brass")
            rf.add_beam(V((sx * 2.58, sy * 2.58, 6.15)), V((sx * 1.82, sy * 1.82, 7.02)), 0.22, 0.20, "Heraldic_Brass")
            rf.add_box(
                (sx * 2.74, sy * 2.74, 6.02),
                (0.46, 0.46, 0.34),
                "Ivory_Trim",
                rot=Matrix.Rotation(radians(45.0), 4, "Z"),
                bevel=0.02,
            )

    # Secondary architectural brushed-gold roof seams framing the outer bays
    for side in (-1.0, 1.0):
        for offset in (-1.75, 1.75):
            rf.add_beam(V((offset, side * 3.82, 4.58)), V((offset * 0.74, side * 2.84, 5.88)), 0.09, 0.09, "Heraldic_Brass")
            rf.add_beam(V((side * 3.82, offset, 4.58)), V((side * 2.84, offset * 0.74, 5.88)), 0.09, 0.09, "Heraldic_Brass")
            rf.add_beam(V((offset * 0.74, side * 2.82, 6.18)), V((offset * 0.56, side * 2.06, 6.98)), 0.08, 0.08, "Heraldic_Brass")
            rf.add_beam(V((side * 2.82, offset * 0.74, 6.18)), V((side * 2.06, offset * 0.56, 6.98)), 0.08, 0.08, "Heraldic_Brass")

    roof_obj = rf.build(col, root, mats)

    # 4 Articulated Art Deco Swallowtail Heraldry Banners (front gate flanks & +X wall)
    banners: list[bpy.types.Object] = []
    banner_specs = [
        ("banner_front_L", V((-2.56, -4.18, 3.72)), -Y),
        ("banner_front_R", V(( 2.56, -4.18, 3.72)), -Y),
        ("banner_side_L",  V(( 3.84, -2.26, 3.55)),  X),
        ("banner_side_R",  V(( 3.84,  2.26, 3.55)),  X),
    ]
    for bname, pos, out in banner_specs:
        bp = PartBuilder(bname, tuple(pos))
        right = Z.cross(out).normalized()
        bp.add_cyl(pos - right * 0.36, pos + right * 0.36, 0.030, 0.030, seg=6, mat="Heraldic_Brass")
        for s in (-1.0, 1.0):
            bp.add_sphere(pos + right * (s * 0.38), 0.048, "Heraldic_Brass", sub=1)
        # Sleek Art Deco geometric chevron-tip pennant
        cloth_uv = [(-0.30, 0.00), (0.30, 0.00), (0.30, -1.26), (0.00, -1.66), (-0.30, -1.26)]
        bp.add_extruded_poly_frame(cloth_uv, pos, right, Z, out, 0.00, 0.042, "team_color")
        bp.add_extruded_poly_frame(
            [(-0.33, 0.02), (0.33, 0.02), (0.33, -1.28), (0.0, -1.71), (-0.33, -1.28)],
            pos, right, Z, out, -0.018, 0.006, "Heraldic_Brass",
        )
        add_starburst_and_sword(bp, pos - Z * 0.68 + out * 0.042, out, Z, scale=1.22, star_mat="Heraldic_Brass", sword_mat="Ivory_Trim")
        banners.append(bp.build(col, root, mats))

    return roof_obj, banners


# ---------------------------------------------------------------------------
# 7. Rooftop Art Deco Air-Balloon Sky-Dock, 4 Mooring Claws & Spire Beacons
# ---------------------------------------------------------------------------


def build_balloon_pad(col, root, mats) -> tuple[bpy.types.Object, list[bpy.types.Object], list[bpy.types.Object]]:
    pad = PartBuilder("balloon_pad", (0.0, 0.0, 7.00))

    # Octagonal stepped Pearl-Ivory, Obsidian & Brushed-Gold Aerodrome Launch Deck (Z = 6.98..7.22)
    pad.add_prism(oct_pts(0.0, 0.0, 2.22), 6.98, 7.12, "Obsidian_Dark")
    pad.add_prism(oct_pts(0.0, 0.0, 2.08), 7.12, 7.18, "Ivory_Armor")
    pad.add_prism(oct_pts(0.0, 0.0, 1.88), 7.18, 7.21, "Recessed_Steel")

    # Concentric Launch Bullseye: Bold Team-Color Octagonal Rim + Warm Sovereign Gold/Amber Tech Core
    pad.add_oct_ring(0.0, 0.0, 1.84, 2.04, 7.18, 7.235, "team_color_glow", segs=8, rot_deg=22.5)
    pad.add_oct_ring(0.0, 0.0, 1.24, 1.38, 7.20, 7.25, "Heraldic_Brass", segs=16, rot_deg=0.0)
    pad.add_oct_ring(0.0, 0.0, 0.88, 1.00, 7.20, 7.24, "Visor_Amber", segs=16, rot_deg=0.0)
    pad.add_cyl((0.0, 0.0, 7.20), (0.0, 0.0, 7.25), 0.44, 0.40, seg=16, mat="Heraldic_Brass")
    pad.add_cyl((0.0, 0.0, 7.24), (0.0, 0.0, 7.27), 0.26, 0.24, seg=16, mat="Visor_Amber")

    # 8 Radial Art Deco Brushed-Gold Compass Ribs across the aerodrome floor
    for i in range(8):
        a = radians(45.0 * i)
        d = V((cos(a), sin(a), 0.0))
        pad.add_beam(d * 0.42 + Z * 7.215, d * 1.86 + Z * 7.215, 0.075, 0.035, "Heraldic_Brass", side_hint=Z)

    # Low sculpted Art Deco brushed-gold perimeter blast curbing around the 8 edges
    pts = oct_pts(0.0, 0.0, 2.14)
    for i in range(8):
        p0 = V((*pts[i], 7.22))
        p1 = V((*pts[(i + 1) % 8], 7.22))
        mid = (p0 + p1) * 0.5
        pad.add_beam(p0.lerp(p1, 0.14), p0.lerp(p1, 0.86), 0.09, 0.11, "Heraldic_Brass", side_hint=Z)
        pad.add_beam(p0.lerp(p1, 0.26) + Z * 0.05, p0.lerp(p1, 0.74) + Z * 0.05, 0.05, 0.05, "Visor_Amber", side_hint=Z)

    pad_obj = pad.build(col, root, mats)

    # 4 Diagonal Articulated Art Deco Mooring Claws at 45, 135, 225, 315 deg
    clamps: list[bpy.types.Object] = []
    for idx, deg in enumerate((45.0, 135.0, 225.0, 315.0), start=1):
        a = radians(deg)
        rad_out = V((cos(a), sin(a), 0.0))
        tan = V((-sin(a), cos(a), 0.0))
        hinge = rad_out * 1.56 + Z * 7.24
        cb = PartBuilder(f"mooring_clamp_{idx:02d}", tuple(hinge))

        # Sculpted Art Deco base knuckle housing
        cb.add_cyl(hinge - tan * 0.18, hinge + tan * 0.18, 0.12, 0.12, seg=8, mat="Heraldic_Brass")
        cb.add_cyl(hinge - tan * 0.21, hinge + tan * 0.21, 0.065, 0.065, seg=8, mat="Recessed_Steel")

        # Stepped wing-profile lower jaw arching inward over the balloon mooring ring
        elbow = rad_out * 1.18 + Z * 7.78
        tip = rad_out * 0.72 + Z * 7.46
        for side in (-1.0, 1.0):
            off = tan * (side * 0.115)
            cb.add_beam(hinge + off, elbow + off, 0.075, 0.15, "Heraldic_Brass", side_hint=tan, bevel=0.008)
        cb.add_beam(hinge, elbow, 0.14, 0.11, "Ivory_Trim", side_hint=tan)
        cb.add_cyl(elbow - tan * 0.17, elbow + tan * 0.17, 0.115, 0.115, seg=10, mat="Obsidian_Dark")
        cb.add_cyl(elbow - tan * 0.185, elbow + tan * 0.185, 0.06, 0.06, seg=8, mat="Heraldic_Brass")

        # Upper articulated grappling claw with bright ivory/gold spine & warm sovereign amber lock shoe
        cb.add_beam(elbow, tip + Z * 0.08, 0.17, 0.15, "Ivory_Trim", side_hint=tan, bevel=0.01)
        cb.add_beam(elbow + Z * 0.05, tip + Z * 0.13, 0.10, 0.08, "Heraldic_Brass", side_hint=tan)
        cb.add_beam(tip + Z * 0.14, tip - Z * 0.03, 0.12, 0.20, "Heraldic_Brass", side_hint=tan, bevel=0.008)
        cb.add_beam(tip + Z * 0.04 - rad_out * 0.07, tip - Z * 0.04 - rad_out * 0.07, 0.08, 0.16, "Visor_Amber", side_hint=tan)
        clamps.append(cb.build(col, pad_obj, mats))

    # 4 Cardinal Art Deco Spire Guidance Beacons at 270, 0, 90, 180 deg (max Z ~ 7.98 m << 9.5 m)
    beacons: list[bpy.types.Object] = []
    for idx, deg in enumerate((270.0, 0.0, 90.0, 180.0), start=1):
        a = radians(deg)
        bc_pos = V((cos(a) * 1.88, sin(a) * 1.88, 7.18))
        bb = PartBuilder(f"pad_beacon_{idx:02d}", tuple(bc_pos))
        bb.add_cyl(bc_pos - Z * 0.06, bc_pos + Z * 0.14, 0.20, 0.15, seg=8, mat="Obsidian_Dark")
        bb.add_cyl(bc_pos + Z * 0.14, bc_pos + Z * 0.24, 0.17, 0.13, seg=8, mat="Heraldic_Brass")
        bb.add_cyl(bc_pos + Z * 0.24, bc_pos + Z * 0.56, 0.11, 0.09, seg=8, mat="Visor_Amber")
        bb.add_cyl(bc_pos + Z * 0.56, bc_pos + Z * 0.78, 0.13, 0.02, seg=8, mat="Heraldic_Brass")
        # 4 tiny vertical Deco cage struts around the glowing beacon lens
        for s_ang in (0.0, 90.0, 180.0, 270.0):
            sa = radians(s_ang)
            off = V((cos(sa) * 0.115, sin(sa) * 0.115, 0.0))
            bb.add_beam(bc_pos + off + Z * 0.20, bc_pos + off + Z * 0.58, 0.026, 0.026, "Heraldic_Brass")
        beacons.append(bb.build(col, pad_obj, mats))

    return pad_obj, clamps, beacons


# ---------------------------------------------------------------------------
# Assemble Scene & Save Keep.blend
# ---------------------------------------------------------------------------


def build_keep() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    keep_col = bpy.data.collections.new("keep")
    scene.collection.children.link(keep_col)

    root = bpy.data.objects.new("keep_root", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 1.0
    keep_col.objects.link(root)

    mats = build_materials()

    plinth = build_plinth(keep_col, root, mats)
    towers = [
        build_corner_tower(keep_col, root, mats, "corner_tower_FL", -1.0, -1.0),
        build_corner_tower(keep_col, root, mats, "corner_tower_FR",  1.0, -1.0),
        build_corner_tower(keep_col, root, mats, "corner_tower_BL", -1.0,  1.0),
        build_corner_tower(keep_col, root, mats, "corner_tower_BR",  1.0,  1.0),
    ]
    walls = build_bastion_walls(keep_col, root, mats)
    gatehouse, portcullis, hearth = build_gatehouse(keep_col, root, mats)
    bay, lantern = build_receiving_bay(keep_col, root, mats)
    roof, banners = build_roof_and_banners(keep_col, root, mats)
    pad, clamps, beacons = build_balloon_pad(keep_col, root, mats)

    all_meshes = [plinth, *towers, walls, gatehouse, portcullis, hearth, bay, lantern, roof, *banners, pad, *clamps, *beacons]

    bpy.context.view_layer.update()
    mn = V((1e9, 1e9, 1e9))
    mx = V((-1e9, -1e9, -1e9))
    total_verts = 0
    total_tris = 0
    for ob in all_meshes:
        me = ob.data
        total_verts += len(me.vertices)
        total_tris += sum(max(0, len(p.vertices) - 2) for p in me.polygons)
        xf = ob.matrix_world
        for v in me.vertices:
            w = xf @ v.co
            mn.x = min(mn.x, w.x); mn.y = min(mn.y, w.y); mn.z = min(mn.z, w.z)
            mx.x = max(mx.x, w.x); mx.y = max(mx.y, w.y); mx.z = max(mx.z, w.z)

    print(
        f"BUILT Art Deco Keep: {len(all_meshes)} meshes, {total_verts} verts, {total_tris} tris | "
        f"bounds min=({mn.x:.3f}, {mn.y:.3f}, {mn.z:.3f}) max=({mx.x:.3f}, {mx.y:.3f}, {mx.z:.3f}) "
        f"size=({mx.x - mn.x:.3f} x {mx.y - mn.y:.3f} x {mx.z - mn.z:.3f})"
    )
    assert mn.x >= -4.90 and mx.x <= 4.90 and mn.y >= -4.90 and mx.y <= 4.90, f"Keep exceeded 9.8x9.8 footprint: {mn}..{mx}"
    assert mn.z >= -0.005 and mx.z < 9.5, f"Keep Z bounds out of spec: {mn.z}..{mx.z}"

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.shading.type = "MATERIAL"
                view.overlay.show_overlays = False
                view.region_3d.view_distance = 19.5
                view.region_3d.view_location = (0.0, 0.0, 3.4)
                view.region_3d.view_perspective = "ORTHO"
                view.region_3d.view_rotation = V((-12, -17, 10)).to_track_quat("Z", "Y")
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    print("SAVED", OUT)


if __name__ == "__main__":
    build_keep()
