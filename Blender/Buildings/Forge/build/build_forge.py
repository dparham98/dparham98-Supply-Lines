"""Builds Forge.blend from scratch: the Arthurian Art Deco Sci-Fi Forge — The Arsenal Bastion.

  blender --background --python build_forge.py

Rebuilds both `forge` and `forge_death_fx` collections cleanly from nothing:
- Footprint: 6 x 6 m (outer plinth 5.96 x 5.96 m, Z = 0 base, Z up, world metres).
- Facing: front ordnance gate & guardian dragon statues face -Y in Blender (+Z in Godot).
- Architecture (Concept F — The Arsenal Bastion):
  1. Left wing: monumental stepped obsidian-and-gold thermal blast-tower & tiered radiator
     stack with flush Art Deco setback fins, glowing `team_color_glow` corner energy flutes,
     molten amber furnace vents, and an integrated front-left octagonal coal Stoke Brazier.
  2. Center hall: enclosed stepped obsidian fabrication hall strapped with fluted pearl-ivory
     Art Deco ribs, inlaid Option B `team_color` roof & cornice chevron bands, upward-fanning
     glowing Art Deco sunburst thermal louvers, twin arched bronze coolant manifolds across
     the front terrace, and a heavy armored ordnance blast-door crowned by a winged visor crest.
  3. Right wing: hexagonal ballistics & armor-sintering reactor turret with inlaid team
     chevron facets and a rotating gilded thermal-reactor core glowing molten amber-gold.
  4. Exterior guardians: two sculpted Art Deco bronze-and-gold Dragon Statues perched on
     stepped pearl-ivory/obsidian pedestals flanking the front apron, plus twin miniature
     Sovereign ordnance crates on a timber loading pallet.

Material budget after painterly_bake (<= 9 total in forge.glb):
- Opaque PBR materials consolidate into `forge_painted_pbr` (albedo + ORM + normal).
- Preserved slots: `team_color`, `team_color_shadow`, `team_color_glow`, `frg_fire`,
  `frg_amber_glow`, `frg_core_hot`, `frg_smoke` (8 materials total).
"""

from __future__ import annotations

import os
import random
from math import cos, pi, radians, sin

import bmesh
import bpy
from mathutils import Matrix, Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "Forge.blend"))

X = V((1.0, 0.0, 0.0))
Y = V((0.0, 1.0, 0.0))
Z = V((0.0, 0.0, 1.0))

random.seed(47)
bpy.ops.wm.read_factory_settings(use_empty=True)

# ---------------------------------------------------------------------------
# Arthurian Art Deco Sci-Fi Material Palette (tuned for rich Filmic Forward+)
# (base_rgb, metallic, roughness, emission_rgb_or_None, emission_strength, alpha)
# ---------------------------------------------------------------------------
MATERIAL_SPECS = {
    # Architectural opaque PBR (baked into forge_painted_pbr atlas on export)
    "Ivory_Armor":      ((0.78, 0.74, 0.66), 0.12, 0.34, None, 0.0, 1.0),
    "Ivory_Trim":       ((0.86, 0.82, 0.74), 0.16, 0.28, None, 0.0, 1.0),
    "Obsidian_Dark":    ((0.030, 0.036, 0.050), 0.44, 0.36, None, 0.0, 1.0),
    "Obsidian_Roof":    ((0.055, 0.063, 0.080), 0.40, 0.34, None, 0.0, 1.0),
    "Slate_Paver":      ((0.26, 0.25, 0.24), 0.05, 0.78, None, 0.0, 1.0),
    "Slate_Paver_Lit":  ((0.34, 0.32, 0.29), 0.05, 0.74, None, 0.0, 1.0),
    "Heraldic_Brass":   ((0.76, 0.50, 0.14), 0.82, 0.25, None, 0.0, 1.0),
    "Bronze_Pipe":      ((0.48, 0.27, 0.11), 0.76, 0.32, None, 0.0, 1.0),
    "Dragon_Bronze":    ((0.60, 0.39, 0.14), 0.82, 0.26, None, 0.0, 1.0),
    "Timber_Oak":       ((0.24, 0.14, 0.065), 0.0, 0.68, None, 0.0, 1.0),
    "Timber_Ebony":     ((0.06, 0.045, 0.038), 0.04, 0.54, None, 0.0, 1.0),
    "Coal_Dark":        ((0.018, 0.018, 0.022), 0.06, 0.64, None, 0.0, 1.0),
    # Preserved TeamPaint slots (unbaked; live-swapped per team in Godot)
    "team_color":        ((0.028, 0.088, 0.44), 0.16, 0.42, None, 0.0, 1.0),
    "team_color_shadow": ((0.014, 0.040, 0.20), 0.12, 0.52, None, 0.0, 1.0),
    "team_color_glow":   ((0.04, 0.22, 0.88), 0.10, 0.22, (0.05, 0.28, 0.98), 1.32, 1.0),
    # Preserved Emissive & Alpha slots (unbaked; rich molten orange-amber without white blowout)
    "frg_fire":          ((0.95, 0.24, 0.02), 0.0, 0.42, (1.00, 0.28, 0.02), 2.55, 1.0),
    "frg_amber_glow":    ((0.88, 0.36, 0.05), 0.08, 0.24, (0.98, 0.38, 0.05), 1.35, 1.0),
    "frg_core_hot":      ((1.00, 0.54, 0.08), 0.04, 0.22, (1.00, 0.56, 0.10), 2.95, 1.0),
    "frg_smoke":         ((0.22, 0.22, 0.24), 0.0, 1.00, None, 0.0, 0.26),
}


def build_materials() -> dict[str, bpy.types.Material]:
    mats: dict[str, bpy.types.Material] = {}
    for name, (col, met, rough, emis, strength, alpha) in MATERIAL_SPECS.items():
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Metallic"].default_value = met
        bsdf.inputs["Roughness"].default_value = rough
        if emis is not None and strength > 0.0:
            bsdf.inputs["Emission Color"].default_value = (*emis, 1.0)
            bsdf.inputs["Emission Strength"].default_value = strength
        if alpha < 0.999:
            bsdf.inputs["Alpha"].default_value = alpha
            mat.blend_method = "BLEND"
        mat.diffuse_color = (*col, alpha)
        mats[name] = mat
    return mats


MATS = build_materials()


# ---------------------------------------------------------------------------
# Modular BMesh Part Builder
# ---------------------------------------------------------------------------
class PartBuilder:
    """Accumulates typed sub-meshes with per-face material slots under one pivot."""

    def __init__(self, name: str, origin: tuple[float, float, float] = (0.0, 0.0, 0.0)):
        self.name = name
        self.origin = V(origin)
        self.bm = bmesh.new()
        self.face_mats: list[str] = []

    def _to_local(self, p) -> V:
        return V(p) - self.origin

    def _append_bm(self, sub: bmesh.types.BMesh, mat_name: str, smooth: bool = False) -> None:
        if len(sub.faces) > 0:
            bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        vert_map = {v: self.bm.verts.new(self._to_local(v.co)) for v in sub.verts}
        for f in sub.faces:
            try:
                nf = self.bm.faces.new([vert_map[v] for v in f.verts])
                nf.smooth = smooth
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

    def add_cyl(
        self,
        center,
        r_bot: float,
        r_top: float,
        depth: float,
        segs: int,
        mat: str,
        rot: Matrix | None = None,
        smooth: bool = False,
    ) -> None:
        sub = bmesh.new()
        xf = Matrix.Translation(V(center)) @ (rot if rot else Matrix.Identity(4))
        bmesh.ops.create_cone(
            sub,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=r_bot,
            radius2=r_top,
            depth=depth,
            matrix=xf,
        )
        self._append_bm(sub, mat, smooth=smooth)

    def add_ico(self, center, radius: float, scale, mat: str, subdiv: int = 1, smooth: bool = True) -> None:
        sub = bmesh.new()
        xf = Matrix.Translation(V(center)) @ Matrix.Diagonal((*V(scale), 1.0))
        bmesh.ops.create_icosphere(sub, subdivisions=subdiv, radius=radius, matrix=xf)
        self._append_bm(sub, mat, smooth=smooth)

    def add_prism(
        self,
        pts2d: list[tuple[float, float]],
        origin,
        u_axis: V,
        v_axis: V,
        w0: float,
        w1: float,
        mat: str,
    ) -> None:
        sub = bmesh.new()
        o = V(origin)
        w_axis = u_axis.cross(v_axis).normalized()
        bot = [sub.verts.new(o + u_axis * u + v_axis * v + w_axis * w0) for u, v in pts2d]
        top = [sub.verts.new(o + u_axis * u + v_axis * v + w_axis * w1) for u, v in pts2d]
        n = len(pts2d)
        sub.faces.new(list(reversed(bot)))
        sub.faces.new(top)
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new([bot[i], bot[j], top[j], top[i]])
        self._append_bm(sub, mat)

    def add_loft(self, rings: list[list[V]], mat: str, cap: bool = True, smooth: bool = False) -> None:
        sub = bmesh.new()
        bm_rings = [[sub.verts.new(V(p)) for p in ring] for ring in rings]
        n = len(bm_rings[0])
        for r_idx in range(len(bm_rings) - 1):
            r0, r1 = bm_rings[r_idx], bm_rings[r_idx + 1]
            for i in range(n):
                j = (i + 1) % n
                sub.faces.new([r0[i], r0[j], r1[j], r1[i]])
        if cap:
            sub.faces.new(list(reversed(bm_rings[0])))
            sub.faces.new(bm_rings[-1])
        self._append_bm(sub, mat, smooth=smooth)

    def add_tube(self, points: list[V], radii: list[float], segs: int, mat: str, cap: bool = True, smooth: bool = False) -> None:
        rings: list[list[V]] = []
        up_ref = V((0.0, 0.0, 1.0))
        for idx, pt in enumerate(points):
            if idx == 0:
                t = (points[1] - points[0]).normalized()
            elif idx == len(points) - 1:
                t = (points[-1] - points[-2]).normalized()
            else:
                t = ((points[idx + 1] - points[idx]).normalized() + (points[idx] - points[idx - 1]).normalized()).normalized()
            ref = up_ref if abs(t.dot(up_ref)) < 0.92 else V((1.0, 0.0, 0.0))
            b1 = t.cross(ref).normalized()
            b2 = t.cross(b1).normalized()
            r = radii[idx]
            ring = []
            for s in range(segs):
                a = 2.0 * pi * s / segs
                ring.append(pt + (b1 * cos(a) + b2 * sin(a)) * r)
            rings.append(ring)
        self.add_loft(rings, mat, cap=cap, smooth=smooth)

    def add_chevron_band(
        self,
        p0: V,
        p1: V,
        z_bot: float,
        z_top: float,
        out_normal: V,
        count: int,
        thickness: float,
        mat_bg: str,
        mat_chev: str,
        mat_trim: str,
    ) -> None:
        span = p1 - p0
        length = span.length
        if length < 0.05:
            return
        u = span.normalized()
        n = out_normal.normalized()
        mid = (p0 + p1) * 0.5
        h = z_top - z_bot
        rot = Matrix(((u.x, n.x, 0.0, 0.0), (u.y, n.y, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
        self.add_box(V((mid.x, mid.y, (z_bot + z_top) * 0.5)) + n * (thickness * 0.4), (length, thickness, h), mat_bg, rot)
        self.add_box(V((mid.x, mid.y, z_top)) + n * (thickness * 0.7), (length + 0.04, thickness * 1.4, 0.055), mat_trim, rot)
        self.add_box(V((mid.x, mid.y, z_bot)) + n * (thickness * 0.7), (length + 0.04, thickness * 1.4, 0.055), mat_trim, rot)
        step = length / max(count, 1)
        for i in range(count):
            t0 = i * step + 0.025
            t1 = (i + 1) * step - 0.025
            tm = 0.5 * (t0 + t1)
            pts_v = [
                (t0, z_bot + 0.03),
                (tm, z_top - 0.03),
                (t1, z_bot + 0.03),
                (t1 - 0.055, z_bot + 0.03),
                (tm, z_top - 0.13),
                (t0 + 0.055, z_bot + 0.03),
            ]
            self.add_prism(pts_v, V((p0.x, p0.y, 0.0)), u, Z, thickness * 0.65, thickness * 1.15, mat_chev)
            pts_dia = [(tm - 0.05, z_bot + 0.035), (tm, z_bot + 0.115), (tm + 0.05, z_bot + 0.035)]
            self.add_prism(pts_dia, V((p0.x, p0.y, 0.0)), u, Z, thickness * 0.65, thickness * 1.25, mat_trim)

    def add_sunburst_arch(
        self,
        center: V,
        u_axis: V,
        out_normal: V,
        width: float,
        height: float,
        rays: int,
    ) -> None:
        """Adds an iconic Art Deco upward-fanning golden sunburst thermal louver window."""
        u = u_axis.normalized()
        n = out_normal.normalized()
        rot = Matrix(((u.x, n.x, 0.0, 0.0), (u.y, n.y, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
        hw = width * 0.5
        # Glowing arched-top molten-amber louver plate
        arch_pts = [
            (-hw, 0.0),
            (-hw, height * 0.62),
            (-hw * 0.52, height),
            (hw * 0.52, height),
            (hw, height * 0.62),
            (hw, 0.0),
        ]
        self.add_prism(arch_pts, center, u, Z, 0.0, 0.05, "frg_amber_glow")
        # Gold arch border molding
        frame_out = [
            (-hw - 0.055, -0.045),
            (-hw - 0.055, height * 0.64),
            (-hw * 0.54, height + 0.055),
            (hw * 0.54, height + 0.055),
            (hw + 0.055, height * 0.64),
            (hw + 0.055, -0.045),
        ]
        # Outer frame bars (bottom sill + side jambs + chamfered crown)
        self.add_box(center + n * 0.045 + Z * (-0.025), (width + 0.12, 0.09, 0.065), "Heraldic_Brass", rot, 0.008)
        self.add_box(center + n * 0.045 + Z * (height + 0.025), (width * 0.56, 0.09, 0.065), "Heraldic_Brass", rot, 0.008)
        for sgn in (-1.0, 1.0):
            self.add_box(center + u * (sgn * (hw + 0.03)) + n * 0.045 + Z * (height * 0.32), (0.065, 0.09, height * 0.68), "Heraldic_Brass", rot, 0.008)
            p_a = center + u * (sgn * (hw + 0.02)) + n * 0.045 + Z * (height * 0.62)
            p_b = center + u * (sgn * (hw * 0.52)) + n * 0.045 + Z * (height + 0.02)
            self.add_tube([p_a, p_b], [0.038, 0.038], 6, "Heraldic_Brass", cap=True, smooth=False)
        # Rising sunrise semicircle hub at bottom center
        self.add_cyl(center + n * 0.055 + Z * 0.02, width * 0.14, width * 0.14, 0.06, 8, "Heraldic_Brass",
                     rot @ Matrix.Rotation(pi / 2, 4, "X"))
        # True upward-fanning Art Deco sunburst rays radiating from bottom center!
        half_span = rays // 2
        for k in range(-half_span, half_span + 1):
            ang = radians(k * (66.0 / max(half_span, 1)))
            dir_r = (u * sin(ang) + Z * cos(ang)).normalized()
            # Clip ray cleanly to the arch box
            max_u = (hw - 0.02) / max(abs(sin(ang)), 1e-4)
            max_z = (height - 0.02) / max(abs(cos(ang)), 1e-4)
            r_len = min(max_u, max_z, height * 1.02)
            p0 = center + n * 0.058 + Z * 0.02
            p1 = p0 + dir_r * r_len
            self.add_tube([p0, p1], [0.024, 0.017], 4, "Heraldic_Brass", cap=True, smooth=False)

    def finish(self, collection: bpy.types.Collection, parent: bpy.types.Object | None = None) -> bpy.types.Object:
        mesh = bpy.data.meshes.new(self.name)
        mat_order: list[str] = []
        mat_idx: dict[str, int] = {}
        for mname in self.face_mats:
            if mname not in mat_idx:
                mat_idx[mname] = len(mat_order)
                mat_order.append(mname)
        for mname in mat_order:
            mesh.materials.append(MATS[mname])

        self.bm.faces.ensure_lookup_table()
        for f, mname in zip(self.bm.faces, self.face_mats):
            f.material_index = mat_idx[mname]
        self.bm.to_mesh(mesh)
        self.bm.free()
        mesh.update()

        ob = bpy.data.objects.new(self.name, mesh)
        collection.objects.link(ob)
        if parent is not None:
            ob.parent = parent
            ob.location = self.origin - parent.location
        else:
            ob.location = self.origin
        return ob


# ---------------------------------------------------------------------------
# Sculpted Exterior Art Deco Guardian Dragon Statue Helper
# ---------------------------------------------------------------------------
def build_dragon_statue(
    col: bpy.types.Collection,
    name: str,
    base_pos: tuple[float, float, float],
    yaw_deg: float,
) -> bpy.types.Object:
    """Sculpted Arthurian Art Deco bronze/gold guardian dragon statue on a stepped pedestal."""
    pb = PartBuilder(name, origin=base_pos)
    yaw = Matrix.Rotation(radians(yaw_deg), 4, "Z")

    def xf(pt: tuple[float, float, float]) -> V:
        return V(base_pos) + (yaw @ V(pt))

    def rxf(extra: Matrix | None = None) -> Matrix:
        return yaw @ (extra if extra else Matrix.Identity(4))

    # 1. Stepped Octagonal Art Deco Pedestal (Z = 0.00 .. 0.56 m)
    pb.add_cyl(xf((0.0, 0.0, 0.06)), 0.43, 0.41, 0.12, 8, "Obsidian_Dark", rxf(Matrix.Rotation(pi / 8, 4, "Z")))
    pb.add_cyl(xf((0.0, 0.0, 0.15)), 0.38, 0.36, 0.06, 8, "Heraldic_Brass", rxf(Matrix.Rotation(pi / 8, 4, "Z")))
    pb.add_cyl(xf((0.0, 0.0, 0.34)), 0.33, 0.31, 0.32, 8, "Ivory_Armor", rxf(Matrix.Rotation(pi / 8, 4, "Z")))
    for k in range(4):
        ang = radians(45 + k * 90)
        pb.add_box(xf((0.30 * cos(ang), 0.30 * sin(ang), 0.34)), (0.09, 0.09, 0.34), "Obsidian_Dark", rxf(Matrix.Rotation(ang, 4, "Z")), 0.012)
    pb.add_cyl(xf((0.0, 0.0, 0.52)), 0.36, 0.37, 0.06, 8, "Heraldic_Brass", rxf(Matrix.Rotation(pi / 8, 4, "Z")))
    pb.add_cyl(xf((0.0, 0.0, 0.565)), 0.32, 0.30, 0.04, 8, "Obsidian_Dark", rxf(Matrix.Rotation(pi / 8, 4, "Z")))
    # Front team-color heraldic shield plaque on pedestal
    pb.add_box(xf((0.0, -0.32, 0.34)), (0.24, 0.05, 0.24), "Heraldic_Brass", rxf(), 0.01)
    pb.add_box(xf((0.0, -0.34, 0.34)), (0.17, 0.04, 0.18), "team_color", rxf(), 0.008)
    pb.add_box(xf((0.0, -0.36, 0.34)), (0.05, 0.03, 0.14), "Heraldic_Brass", rxf())

    # 2. Seated Heraldic Art Deco Dragon Body (Z = 0.58 .. 1.88 m)
    z0 = 0.58
    spine_pts = [
        V((0.0, 0.16, z0 + 0.10)),
        V((0.0, 0.11, z0 + 0.26)),
        V((0.0, 0.04, z0 + 0.45)),
        V((0.0, -0.05, z0 + 0.62)),
        V((0.0, -0.09, z0 + 0.74)),
    ]
    spine_rx = [0.165, 0.195, 0.18, 0.155, 0.105]
    spine_ry = [0.185, 0.205, 0.185, 0.165, 0.115]
    torso_rings = []
    for pt, rx, ry in zip(spine_pts, spine_rx, spine_ry):
        ring = []
        for s in range(8):
            a = 2.0 * pi * s / 8.0 + pi / 8.0
            lp = pt + V((cos(a) * rx, sin(a) * ry, 0.0))
            ring.append(xf((lp.x, lp.y, lp.z)))
        torso_rings.append(ring)
    pb.add_loft(torso_rings, "Dragon_Bronze", cap=True, smooth=False)

    # Gilded Art Deco chevron chestplate + glowing team-color diamond core
    for tier in range(3):
        zt = z0 + 0.38 + tier * 0.11
        pb.add_box(xf((0.0, -0.15 - tier * 0.015, zt)), (0.20 - tier * 0.025, 0.08, 0.075),
                   "Heraldic_Brass", rxf(Matrix.Rotation(radians(-16), 4, "X")), 0.012)
    pb.add_box(xf((0.0, -0.21, z0 + 0.54)), (0.065, 0.04, 0.095), "team_color_glow",
               rxf(Matrix.Rotation(radians(-18), 4, "X") @ Matrix.Rotation(radians(45), 4, "Y")))

    # Muscular haunches & braced forelegs
    for side in (-1.0, 1.0):
        pb.add_box(xf((side * 0.165, 0.10, z0 + 0.17)), (0.11, 0.24, 0.20), "Dragon_Bronze",
                   rxf(Matrix.Rotation(radians(side * 12), 4, "Z") @ Matrix.Rotation(radians(18), 4, "X")), 0.024)
        pb.add_box(xf((side * 0.175, 0.02, z0 + 0.04)), (0.11, 0.16, 0.07), "Heraldic_Brass", rxf(), 0.012)
        pb.add_box(xf((side * 0.145, -0.10, z0 + 0.42)), (0.092, 0.105, 0.26), "Dragon_Bronze",
                   rxf(Matrix.Rotation(radians(-14), 4, "X") @ Matrix.Rotation(radians(side * -8), 4, "Y")), 0.018)
        pb.add_box(xf((side * 0.135, -0.17, z0 + 0.20)), (0.082, 0.092, 0.28), "Dragon_Bronze",
                   rxf(Matrix.Rotation(radians(6), 4, "X")), 0.015)
        pb.add_box(xf((side * 0.135, -0.20, z0 + 0.045)), (0.11, 0.15, 0.075), "Heraldic_Brass", rxf(), 0.014)
        pb.add_box(xf((side * 0.185, -0.05, z0 + 0.60)), (0.09, 0.16, 0.13), "Heraldic_Brass",
                   rxf(Matrix.Rotation(radians(side * 18), 4, "Y")), 0.016)

    # S-curved Art Deco neck + dorsal crest spines
    neck_pts = [xf((0.0, -0.07, z0 + 0.70)), xf((0.0, -0.02, z0 + 0.85)), xf((0.0, -0.05, z0 + 1.00)), xf((0.0, -0.11, z0 + 1.13))]
    pb.add_tube(neck_pts, [0.11, 0.092, 0.078, 0.070], 8, "Dragon_Bronze", cap=True, smooth=False)
    for dx, dy, dz, pitch in ((0.0, 0.13, z0 + 0.42, -25), (0.0, 0.08, z0 + 0.56, -18),
                              (0.0, 0.03, z0 + 0.72, -10), (0.0, 0.04, z0 + 0.87, 5), (0.0, 0.02, z0 + 1.01, 12)):
        pb.add_box(xf((dx, dy, dz)), (0.040, 0.10, 0.11), "Heraldic_Brass", rxf(Matrix.Rotation(radians(pitch), 4, "X")), 0.008)

    # Sleek Angular Art Deco Dragon Head (tapered snout & crown horns)
    pb.add_box(xf((0.0, -0.14, z0 + 1.17)), (0.145, 0.19, 0.135), "Dragon_Bronze", rxf(Matrix.Rotation(radians(-8), 4, "X")), 0.02)
    pb.add_box(xf((0.0, -0.29, z0 + 1.14)), (0.095, 0.21, 0.082), "Dragon_Bronze", rxf(Matrix.Rotation(radians(-12), 4, "X")), 0.014)
    pb.add_box(xf((0.0, -0.37, z0 + 1.13)), (0.070, 0.07, 0.062), "Heraldic_Brass", rxf(Matrix.Rotation(radians(-10), 4, "X")), 0.009)
    pb.add_box(xf((0.0, -0.26, z0 + 1.06)), (0.078, 0.18, 0.048), "Obsidian_Dark", rxf(Matrix.Rotation(radians(14), 4, "X")), 0.009)
    pb.add_box(xf((0.0, -0.21, z0 + 1.23)), (0.145, 0.15, 0.042), "Heraldic_Brass", rxf(Matrix.Rotation(radians(-15), 4, "X")), 0.008)
    for side in (-1.0, 1.0):
        horn_pts = [xf((side * 0.065, -0.11, z0 + 1.23)), xf((side * 0.11, 0.03, z0 + 1.32)), xf((side * 0.145, 0.17, z0 + 1.39))]
        pb.add_tube(horn_pts, [0.028, 0.020, 0.006], 6, "Heraldic_Brass", cap=True, smooth=False)
        pb.add_box(xf((side * 0.088, -0.10, z0 + 1.11)), (0.028, 0.14, 0.068), "Heraldic_Brass",
                   rxf(Matrix.Rotation(radians(side * 24), 4, "Z") @ Matrix.Rotation(radians(15), 4, "X")), 0.006)
        pb.add_box(xf((side * 0.074, -0.21, z0 + 1.17)), (0.024, 0.042, 0.024), "frg_amber_glow", rxf())

    # Swept-back Folded Art Deco Faceted Fan-Wings
    for side in (-1.0, 1.0):
        spar_pts = [
            xf((side * 0.15, 0.02, z0 + 0.58)),
            xf((side * 0.31, 0.17, z0 + 0.88)),
            xf((side * 0.37, 0.33, z0 + 1.18)),
            xf((side * 0.34, 0.46, z0 + 1.33)),
        ]
        pb.add_tube(spar_pts, [0.046, 0.038, 0.028, 0.012], 6, "Heraldic_Brass", cap=True, smooth=False)
        for k in range(5):
            u = k / 4.0
            blade_len = 0.48 - u * 0.14
            bx = side * (0.20 + u * 0.14)
            by = 0.18 + u * 0.14
            bz = z0 + 0.62 + u * 0.45 - 0.16 * (1.0 - u)
            w_rot = rxf(Matrix.Rotation(radians(side * (28 - u * 8)), 4, "Z")
                        @ Matrix.Rotation(radians(side * (22 + u * 10)), 4, "Y")
                        @ Matrix.Rotation(radians(-32 - u * 18), 4, "X"))
            pb.add_box(xf((bx, by, bz)), (0.034, 0.115, blade_len), "Obsidian_Dark" if k % 2 else "Dragon_Bronze", w_rot, 0.005)
            pb.add_box(xf((bx + side * 0.016, by - 0.03, bz + 0.02)), (0.022, 0.034, blade_len * 0.96), "Heraldic_Brass", w_rot, 0.004)

    # Curled Dragon Tail
    tail_dir = -1.0 if yaw_deg > 0 else 1.0
    tail_pts = [
        xf((0.0, 0.21, z0 + 0.09)),
        xf((tail_dir * 0.16, 0.28, z0 + 0.07)),
        xf((tail_dir * 0.28, 0.17, z0 + 0.06)),
        xf((tail_dir * 0.29, 0.00, z0 + 0.07)),
        xf((tail_dir * 0.25, -0.14, z0 + 0.09)),
    ]
    pb.add_tube(tail_pts, [0.084, 0.064, 0.048, 0.034, 0.016], 6, "Dragon_Bronze", cap=True, smooth=False)
    pb.add_box(xf((tail_dir * 0.25, -0.18, z0 + 0.10)), (0.055, 0.09, 0.035), "Heraldic_Brass",
               rxf(Matrix.Rotation(radians(45), 4, "Z")), 0.005)

    return pb.finish(col)


# ===========================================================================
# BUILD MAIN `forge` COLLECTION
# ===========================================================================
C = bpy.data.collections.new("forge")
bpy.context.scene.collection.children.link(C)
B0 = 0.22

# ---------------------------------------------------------------------------
# 1. PLINTH: Stepped Obsidian & Ivory Foundation + Sovereign Timber Apron
# ---------------------------------------------------------------------------
P = PartBuilder("plinth")
P.add_box((0.0, 0.0, 0.09), (5.96, 5.96, 0.18), "Obsidian_Dark", bevel=0.025)
P.add_box((0.0, 0.0, 0.19), (5.84, 5.84, 0.06), "Ivory_Armor", bevel=0.015)
P.add_box((0.0, 0.05, 0.205), (5.42, 5.32, 0.05), "Slate_Paver", bevel=0.01)
for ix in range(-4, 5):
    for iy in range(-4, 4):
        px = ix * 0.60
        py = iy * 0.62 - 0.10
        if abs(px) > 2.48 or py < -2.62 or py > 2.38:
            continue
        P.add_box((px, py, B0 + 0.01), (0.56, 0.58, 0.03), "Slate_Paver_Lit" if (ix + iy) % 2 == 0 else "Slate_Paver", bevel=0.006)

# Warm honey-oak & ebony timber marquetry inlay strip across the front loading apron
P.add_box((0.0, -2.05, B0 + 0.016), (3.16, 0.72, 0.032), "Timber_Ebony", bevel=0.006)
for k in range(7):
    P.add_box((-1.32 + k * 0.44, -2.05, B0 + 0.022), (0.39, 0.62, 0.028), "Timber_Oak", bevel=0.005)
P.add_box((0.0, -2.42, B0 + 0.025), (3.20, 0.06, 0.03), "Heraldic_Brass")
P.add_box((0.0, -1.68, B0 + 0.025), (3.20, 0.06, 0.03), "Heraldic_Brass")

# Front monumental entrance steps centered on -Y
for step_i in range(3):
    w = 1.66 + step_i * 0.12
    y = -2.62 - step_i * 0.13
    z = B0 - 0.03 - step_i * 0.065
    P.add_box((0.0, y, z), (w, 0.16, 0.07), "Ivory_Trim" if step_i == 0 else "Ivory_Armor", bevel=0.01)
for sx in (-0.94, 0.94):
    P.add_box((sx, -2.74, 0.14), (0.14, 0.44, 0.24), "Obsidian_Dark", bevel=0.015)
    P.add_box((sx, -2.74, 0.27), (0.16, 0.46, 0.04), "Heraldic_Brass", bevel=0.008)
for cx in (-2.86, 2.86):
    for cy in (-2.86, 2.86):
        P.add_box((cx, cy, 0.14), (0.24, 0.24, 0.22), "Heraldic_Brass", bevel=0.015)

plinth = P.finish(C)

# ---------------------------------------------------------------------------
# 2. LEFT WING: Stepped Art Deco Thermal Blast-Tower & Coal Stoke Brazier
# ---------------------------------------------------------------------------
TX, TY = -1.88, 0.56
P = PartBuilder("blast_tower", origin=(TX, TY, B0))

# Tier 1: Heavy armored obsidian tower base (Z = B0 .. 2.34 m)
P.add_box((TX, TY, B0 + 1.06), (1.72, 2.18, 2.12), "Obsidian_Dark", bevel=0.03)
P.add_box((TX, TY, B0 + 0.12), (1.84, 2.30, 0.24), "Obsidian_Roof", bevel=0.025)
P.add_box((TX, TY, B0 + 2.12), (1.82, 2.28, 0.11), "Heraldic_Brass", bevel=0.018)

# Tier 2: Setback thermal radiator chamber (Z = 2.34 .. 3.88 m)
P.add_box((TX, TY + 0.06, 3.11), (1.38, 1.68, 1.54), "Obsidian_Dark", bevel=0.028)
P.add_box((TX, TY + 0.06, 3.88), (1.48, 1.78, 0.10), "Heraldic_Brass", bevel=0.015)

# Tier 3: Stepped Art Deco exhaust crown (Z = 3.88 .. 4.96 m)
P.add_box((TX, TY + 0.10, 4.42), (1.06, 1.20, 1.08), "Obsidian_Roof", bevel=0.024)
P.add_box((TX, TY + 0.10, 4.96), (1.16, 1.30, 0.09), "Heraldic_Brass", bevel=0.015)

# Tier 4: Crown chimney flue collar (Z = 4.96 .. 5.38 m)
P.add_box((TX, TY + 0.10, 5.17), (0.86, 0.94, 0.42), "Obsidian_Dark", bevel=0.02)
P.add_box((TX, TY + 0.10, 5.37), (0.94, 1.02, 0.07), "Heraldic_Brass", bevel=0.012)
P.add_box((TX, TY + 0.10, 5.31), (0.64, 0.72, 0.06), "Coal_Dark")

# Flush Stepped Art Deco Skyscraper Radiator Fins (tight against each obsidian setback!)
for side in (-1.0, 1.0):
    # Inner tall fins flush on Tier 1 + Tier 2 + Tier 3
    P.add_box((TX + side * 0.24, TY - 0.56, 3.05), (0.11, 0.20, 3.72), "Heraldic_Brass", bevel=0.012)
    P.add_box((TX + side * 0.24, TY + 0.72, 3.05), (0.11, 0.20, 3.72), "Heraldic_Brass", bevel=0.012)
    # Mid setback fins flush on Tier 1 + Tier 2
    P.add_box((TX + side * 0.44, TY - 0.78, 2.15), (0.11, 0.18, 3.38), "Heraldic_Brass", bevel=0.012)
    P.add_box((TX + side * 0.44, TY + 0.90, 2.15), (0.11, 0.18, 3.38), "Heraldic_Brass", bevel=0.012)
    # Lower buttress fins flush on Tier 1
    P.add_box((TX + side * 0.62, TY - 1.06, 1.30), (0.11, 0.14, 2.08), "Heraldic_Brass", bevel=0.012)
    P.add_box((TX + side * 0.62, TY + 1.06, 1.30), (0.11, 0.14, 2.08), "Heraldic_Brass", bevel=0.012)
    # Outer left face stepped fins
    P.add_box((TX - 0.72, TY + 0.06 + side * 0.28, 2.15), (0.16, 0.11, 3.38), "Heraldic_Brass", bevel=0.012)
    P.add_box((TX - 0.88, TY + side * 0.52, 1.30), (0.14, 0.11, 2.08), "Heraldic_Brass", bevel=0.012)

# Glowing vertical Option B `team_color_glow` Art Deco corner energy fins on Blast-Tower!
for cx, cy in ((-0.74, -0.92), (-0.74, 0.92), (0.74, -0.92)):
    P.add_box((TX + cx, TY + cy, 2.75), (0.19, 0.19, 1.96), "Obsidian_Roof", bevel=0.016)
    P.add_box((TX + cx * 1.07, TY + cy * 1.04, 2.78), (0.11, 0.11, 1.72), "team_color_glow", bevel=0.012)
    P.add_box((TX + cx, TY + cy, 3.75), (0.21, 0.21, 0.07), "Heraldic_Brass", bevel=0.01)

# Glowing molten-amber furnace louvers recessed inside the tower tiers
for z_slit, h_slit, y_front, x_left in ((3.05, 0.92, TY - 0.72, TX - 0.70), (4.42, 0.56, TY - 0.52, TX - 0.54)):
    P.add_box((TX, y_front, z_slit), (0.34, 0.08, h_slit), "frg_amber_glow")
    P.add_box((x_left, TY + 0.08, z_slit), (0.08, 0.36, h_slit), "frg_amber_glow")
    for bx in (-0.09, 0.09):
        P.add_box((TX + bx, y_front - 0.04, z_slit), (0.036, 0.05, h_slit + 0.04), "Heraldic_Brass")
    for by in (-0.10, 0.10):
        P.add_box((x_left - 0.04, TY + 0.08 + by, z_slit), (0.05, 0.036, h_slit + 0.04), "Heraldic_Brass")

# Integrated Front-Left Coal Stoke Brazier Alcove & Octagonal Cauldron
BX, BY = TX, -0.94
P.add_box((BX, BY + 0.28, B0 + 0.88), (1.28, 0.66, 1.76), "Obsidian_Dark", bevel=0.025)
for side in (-1.0, 1.0):
    P.add_box((BX + side * 0.55, BY + 0.02, B0 + 0.84), (0.24, 0.62, 1.68), "Obsidian_Roof", bevel=0.02)
    P.add_box((BX + side * 0.55, BY - 0.26, B0 + 0.86), (0.14, 0.12, 1.66), "Heraldic_Brass", bevel=0.012)
P.add_box((BX, BY + 0.04, B0 + 1.72), (1.34, 0.74, 0.16), "Heraldic_Brass", bevel=0.018)
P.add_box((BX, BY + 0.02, B0 + 0.92), (0.74, 0.12, 1.08), "frg_amber_glow")
for bar in (-0.22, 0.0, 0.22):
    P.add_box((BX + bar, BY - 0.04, B0 + 0.92), (0.045, 0.06, 1.12), "Obsidian_Dark")

# Heavy octagonal coal Stoke Brazier cauldron
P.add_cyl((BX, BY - 0.36, B0 + 0.10), 0.44, 0.36, 0.20, 8, "Obsidian_Dark", Matrix.Rotation(pi / 8, 4, "Z"))
P.add_cyl((BX, BY - 0.36, B0 + 0.24), 0.30, 0.34, 0.10, 8, "Heraldic_Brass", Matrix.Rotation(pi / 8, 4, "Z"))
P.add_cyl((BX, BY - 0.36, B0 + 0.46), 0.32, 0.46, 0.34, 8, "Obsidian_Roof", Matrix.Rotation(pi / 8, 4, "Z"))
P.add_cyl((BX, BY - 0.36, B0 + 0.64), 0.48, 0.46, 0.08, 8, "Heraldic_Brass", Matrix.Rotation(pi / 8, 4, "Z"))
P.add_cyl((BX, BY - 0.36, B0 + 0.62), 0.37, 0.37, 0.06, 8, "Coal_Dark")
for k in range(8):
    ang = k * 2.0 * pi / 8.0
    r_c = 0.22 if k > 0 else 0.0
    P.add_ico((BX + cos(ang) * r_c, BY - 0.36 + sin(ang) * r_c, B0 + 0.68), 0.095, (1.15, 1.0, 0.65), "Coal_Dark", subdiv=1, smooth=False)

blast_tower = P.finish(C)

# ---------------------------------------------------------------------------
# 3. CENTER HALL: Enclosed Ribbed Fabrication Hall & Winged-Visor Ordnance Gate
# ---------------------------------------------------------------------------
HX, HY = 0.08, 0.22
P = PartBuilder("hall_body", origin=(HX, HY, B0))

# Lower armored obsidian main foundry bastion
P.add_box((HX, HY, B0 + 0.96), (2.28, 3.66, 1.92), "Obsidian_Dark", bevel=0.03)
P.add_box((HX, HY, B0 + 0.12), (2.36, 3.74, 0.24), "Obsidian_Roof", bevel=0.02)

# Bold Option B `team_color` Art Deco Chevron Cornice Frieze wrapping front, right & rear
Z_FR_B, Z_FR_T = B0 + 1.56, B0 + 1.94
P.add_chevron_band(
    V((HX - 1.12, HY - 1.83, 0.0)), V((HX + 1.14, HY - 1.83, 0.0)),
    Z_FR_B, Z_FR_T, V((0.0, -1.0, 0.0)), 6, 0.06, "Obsidian_Roof", "team_color", "Heraldic_Brass"
)
P.add_chevron_band(
    V((HX + 1.14, HY - 1.82, 0.0)), V((HX + 1.14, HY + 1.82, 0.0)),
    Z_FR_B, Z_FR_T, V((1.0, 0.0, 0.0)), 8, 0.06, "Obsidian_Roof", "team_color", "Heraldic_Brass"
)
P.add_chevron_band(
    V((HX + 1.14, HY + 1.83, 0.0)), V((HX - 1.12, HY + 1.83, 0.0)),
    Z_FR_B, Z_FR_T, V((0.0, 1.0, 0.0)), 6, 0.06, "Obsidian_Roof", "team_color", "Heraldic_Brass"
)
# Top flat roof terrace plate + crisp front-terrace inlaid team_color chevron accent (reads from play zoom!)
P.add_box((HX, HY, B0 + 1.98), (2.38, 3.76, 0.10), "Obsidian_Roof", bevel=0.018)
P.add_box((HX, HY - 1.28, B0 + 2.04), (1.96, 0.72, 0.04), "team_color", bevel=0.006)
P.add_box((HX, HY - 1.28, B0 + 2.055), (2.04, 0.08, 0.04), "Heraldic_Brass")
P.add_box((HX, HY - 1.62, B0 + 2.055), (2.04, 0.08, 0.04), "Heraldic_Brass")

# Right-flank pearl-ivory fluted buttresses & glowing thermal lancet slit
for iy in (-1.22, -0.62):
    P.add_box((HX + 1.16, HY + iy, B0 + 0.78), (0.22, 0.26, 1.52), "Ivory_Armor", bevel=0.018)
    P.add_box((HX + 1.24, HY + iy, B0 + 0.78), (0.08, 0.10, 1.44), "Ivory_Trim", bevel=0.008)
    P.add_box((HX + 1.16, HY + iy, B0 + 1.54), (0.26, 0.30, 0.06), "Heraldic_Brass", bevel=0.01)
P.add_box((HX + 1.15, HY - 0.92, B0 + 0.86), (0.06, 0.20, 0.82), "frg_amber_glow")
P.add_box((HX + 1.17, HY - 0.92, B0 + 0.86), (0.06, 0.04, 0.86), "Heraldic_Brass")

# Upper Vaulted / Chamfered Dark-Obsidian Art Deco Clerestory Hall (Z = 2.24 .. 3.76 m)
UX, UY = HX - 0.06, HY + 0.64
vault_profile = [
    (-0.88, 2.22),
    (-0.88, 3.22),
    (-0.46, 3.70),
    (0.46, 3.70),
    (0.88, 3.22),
    (0.88, 2.22),
]
P.add_prism(vault_profile, (UX, UY, 0.0), X, Z, -1.18, 1.18, "Obsidian_Dark")

# Bold Option B `team_color` inlaid panels along the chamfered upper roof slopes (crystal clear from play-zoom!)
for side in (-1.0, 1.0):
    slope_rot = Matrix.Rotation(radians(side * -48.0), 4, "Y")
    P.add_box((UX + side * 0.68, UY, 3.47), (0.48, 2.18, 0.05), "team_color", slope_rot)
    P.add_box((UX + side * 0.69, UY, 3.48), (0.08, 2.22, 0.055), "Heraldic_Brass", slope_rot)
# Gold crown ridge trim running along the top of the clerestory vault
P.add_box((UX, UY, 3.72), (0.86, 2.38, 0.055), "Obsidian_Roof", bevel=0.01)
P.add_box((UX, UY, 3.75), (0.14, 2.40, 0.05), "Heraldic_Brass", bevel=0.008)

# 4 Sleek Sweeping Fluted Pearl-Ivory Art Deco Buttress Ribs strapping the dark obsidian vault!
# Inset cleanly from the front face so the dark obsidian gable wall & sunburst arch shine!
for ry in (-0.98, -0.33, 0.33, 0.98):
    rib_prof = [
        (-0.96, 2.20),
        (-0.96, 3.26),
        (-0.50, 3.79),
        (0.50, 3.79),
        (0.96, 3.26),
        (0.96, 2.20),
    ]
    P.add_prism(rib_prof, (UX, UY + ry, 0.0), X, Z, -0.105, 0.105, "Ivory_Armor")
    P.add_prism(
        [(-0.99, 2.22), (-0.99, 3.27), (-0.51, 3.82), (0.51, 3.82), (0.99, 3.27), (0.99, 2.22)],
        (UX, UY + ry, 0.0), X, Z, -0.028, 0.028, "Heraldic_Brass"
    )

# True Upward-Fanning Art Deco Golden Sunburst Thermal Louvers on clerestory front & right!
P.add_sunburst_arch(V((UX, UY - 1.19, 2.36)), X, V((0.0, -1.0, 0.0)), width=0.98, height=0.84, rays=7)
for bay_y in (-0.66, 0.0, 0.66):
    P.add_sunburst_arch(V((UX + 0.89, UY + bay_y, 2.38)), Y, V((1.0, 0.0, 0.0)), width=0.46, height=0.72, rays=5)

# Prominent Twin Arched Bronze Thermal Coolant Pipes crossing the open front-right roof terrace!
for pipe_y, z_peak in ((-0.26, 2.66), (-0.72, 2.52)):
    pipe_pts = [
        V((UX + 0.72, pipe_y, 2.28)),
        V((UX + 0.96, pipe_y, z_peak + 0.14)),
        V((UX + 1.38, pipe_y, z_peak + 0.14)),
        V((UX + 1.66, pipe_y, 2.26)),
    ]
    P.add_tube(pipe_pts, [0.115, 0.115, 0.115, 0.115], 10, "Bronze_Pipe", cap=True, smooth=False)
    for ring_p in (pipe_pts[1], pipe_pts[2]):
        P.add_cyl(ring_p, 0.155, 0.155, 0.085, 10, "Heraldic_Brass", Matrix.Rotation(pi / 2, 4, "Y"))
# Rear upper coolant bridge pipe into turret
pipe_rear = [
    V((UX + 0.86, UY - 0.18, 2.68)),
    V((UX + 1.32, UY - 0.18, 2.74)),
    V((UX + 1.72, UY - 0.18, 2.26)),
]
P.add_tube(pipe_rear, [0.115, 0.115, 0.115], 10, "Bronze_Pipe", cap=True, smooth=False)
P.add_cyl(pipe_rear[1], 0.155, 0.155, 0.085, 10, "Heraldic_Brass", Matrix.Rotation(pi / 2, 4, "Y"))

# Lower exterior side pressure pipes along front-right wall
for px_off in (-0.10, 0.10):
    lp = [V((HX + 1.24, HY - 1.48 + px_off, B0 + 0.04)), V((HX + 1.24, HY - 1.48 + px_off, B0 + 0.56)), V((HX + 1.06, HY - 1.48 + px_off, B0 + 0.64))]
    P.add_tube(lp, [0.055, 0.055, 0.055], 8, "Bronze_Pipe", cap=True, smooth=False)

# Grand Front Armored Ordnance Blast-Door & Winged Space-Knight Visor Crest (-Y face)
GX, GY = 0.02, -1.62
for side in (-1.0, 1.0):
    P.add_box((GX + side * 0.72, GY - 0.06, B0 + 0.88), (0.34, 0.34, 1.76), "Ivory_Armor", bevel=0.02)
    P.add_box((GX + side * 0.72, GY - 0.22, B0 + 0.88), (0.12, 0.08, 1.62), "Ivory_Trim", bevel=0.008)
    P.add_box((GX + side * 0.72, GY - 0.08, B0 + 1.78), (0.38, 0.38, 0.08), "Heraldic_Brass", bevel=0.012)
ped_pts = [(-0.92, B0 + 1.62), (-0.92, B0 + 1.92), (-0.42, B0 + 2.22), (0.42, B0 + 2.22), (0.92, B0 + 1.92), (0.92, B0 + 1.62)]
P.add_prism(ped_pts, (GX, GY - 0.04, 0.0), X, Z, -0.22, 0.22, "Obsidian_Dark")
P.add_prism(
    [(-0.95, B0 + 1.92), (-0.43, B0 + 2.26), (0.43, B0 + 2.26), (0.95, B0 + 1.92),
     (0.84, B0 + 1.88), (0.38, B0 + 2.18), (-0.38, B0 + 2.18), (-0.84, B0 + 1.88)],
    (GX, GY - 0.14, 0.0), X, Z, -0.14, 0.14, "Ivory_Armor"
)
# Heavy armored blast-door leaves
P.add_box((GX, GY + 0.02, B0 + 0.74), (1.12, 0.14, 1.46), "Obsidian_Roof", bevel=0.015)
for hz in (0.36, 0.66, 0.96, 1.26):
    P.add_box((GX, GY - 0.06, B0 + hz), (1.06, 0.05, 0.045), "Heraldic_Brass")
for sgn in (-1.0, 1.0):
    P.add_box((GX, GY - 0.08, B0 + 0.64), (0.96, 0.05, 0.055), "Heraldic_Brass", Matrix.Rotation(radians(sgn * 28), 4, "Y"))
P.add_box((GX, GY - 0.05, B0 + 0.72), (0.04, 0.04, 1.38), "frg_amber_glow")
P.add_box((GX, GY - 0.09, B0 + 0.72), (0.14, 0.05, 0.14), "Heraldic_Brass", Matrix.Rotation(radians(45), 4, "Y"))
P.add_box((GX, GY - 0.11, B0 + 0.72), (0.07, 0.04, 0.07), "team_color_glow", Matrix.Rotation(radians(45), 4, "Y"))

# Sculpted Art Deco Winged Space-Knight Visor Crest over the gate
P.add_cyl((GX, GY - 0.24, B0 + 1.72), 0.16, 0.14, 0.28, 6, "Heraldic_Brass", Matrix.Rotation(pi / 6, 4, "Z"))
P.add_box((GX, GY - 0.34, B0 + 1.73), (0.14, 0.04, 0.055), "team_color_glow")
for side in (-1.0, 1.0):
    for w_i in range(3):
        P.add_box(
            (GX + side * (0.32 + w_i * 0.14), GY - 0.24, B0 + 1.78 - w_i * 0.045),
            (0.32 - w_i * 0.04, 0.07, 0.055),
            "Heraldic_Brass" if w_i != 1 else "team_color",
            Matrix.Rotation(radians(side * (12 - w_i * 5)), 4, "Y"),
            0.008,
        )

hall_body = P.finish(C)

# ---------------------------------------------------------------------------
# 4. RIGHT WING: Hexagonal Ballistics & Armor-Sintering Reactor Turret
# ---------------------------------------------------------------------------
RX, RY = 1.92, 0.30
P = PartBuilder("reactor_turret", origin=(RX, RY, B0))

P.add_cyl((RX, RY, B0 + 0.14), 1.04, 1.00, 0.28, 6, "Obsidian_Roof", Matrix.Rotation(pi / 6, 4, "Z"))
P.add_cyl((RX, RY, B0 + 1.12), 0.94, 0.92, 1.84, 6, "Obsidian_Dark", Matrix.Rotation(pi / 6, 4, "Z"))
P.add_cyl((RX, RY, B0 + 2.08), 1.00, 0.98, 0.12, 6, "Heraldic_Brass", Matrix.Rotation(pi / 6, 4, "Z"))
# Top deck collar inlaid with crisp team_color hex ring (reads cleanly from RTS top-down!)
P.add_cyl((RX, RY, B0 + 2.18), 0.90, 0.86, 0.12, 6, "team_color", Matrix.Rotation(pi / 6, 4, "Z"))
P.add_cyl((RX, RY, B0 + 2.25), 0.78, 0.76, 0.08, 6, "Obsidian_Roof", Matrix.Rotation(pi / 6, 4, "Z"))

for k in range(6):
    ang = radians(30 + k * 60)
    P.add_box((RX + 0.91 * cos(ang), RY + 0.91 * sin(ang), B0 + 1.12), (0.18, 0.18, 1.88), "Obsidian_Roof", Matrix.Rotation(ang, 4, "Z"), 0.016)
    P.add_box((RX + 0.96 * cos(ang), RY + 0.96 * sin(ang), B0 + 1.12), (0.09, 0.07, 1.82), "Heraldic_Brass", Matrix.Rotation(ang, 4, "Z"), 0.008)

    f_ang = radians(k * 60)
    if cos(f_ang) < -0.5:
        continue
    fn = V((cos(f_ang), sin(f_ang), 0.0))
    fu = V((-sin(f_ang), cos(f_ang), 0.0))
    f_center = V((RX, RY, 0.0)) + fn * 0.83
    f_rot = Matrix(((fu.x, fn.x, 0.0, 0.0), (fu.y, fn.y, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0), (0.0, 0.0, 0.0, 1.0)))
    P.add_box(f_center + V((0.0, 0.0, B0 + 1.08)), (0.52, 0.06, 1.48), "team_color", f_rot)
    for tier in range(3):
        zt = B0 + 0.62 + tier * 0.36
        pts_c = [(-0.24, zt + 0.16), (0.0, zt - 0.04), (0.24, zt + 0.16),
                 (0.24, zt + 0.23), (0.0, zt + 0.03), (-0.24, zt + 0.23)]
        P.add_prism(pts_c, f_center, fu, Z, 0.01, 0.055, "Heraldic_Brass")

# Protective outer crown of 8 stepped Art Deco obsidian-and-gold radiator fins around reactor core
for k in range(8):
    ang = radians(k * 45 + 22.5)
    fn = V((cos(ang), sin(ang), 0.0))
    P.add_box(
        (RX + fn.x * 0.64, RY + fn.y * 0.64, B0 + 2.66),
        (0.28, 0.16, 0.82),
        "Obsidian_Dark",
        Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(radians(-12), 4, "Y"),
        0.014,
    )
    P.add_box(
        (RX + fn.x * 0.72, RY + fn.y * 0.72, B0 + 2.68),
        (0.08, 0.18, 0.84),
        "Heraldic_Brass",
        Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(radians(-12), 4, "Y"),
        0.008,
    )
P.add_cyl((RX, RY, B0 + 3.06), 0.56, 0.50, 0.10, 12, "Heraldic_Brass")
P.add_cyl((RX, RY, B0 + 3.02), 0.42, 0.42, 0.16, 12, "Obsidian_Dark")

reactor_turret = P.finish(C)

# ---------------------------------------------------------------------------
# 5. ANIMATED MECHANICAL PARTS: Rotating Sintering Reactor Core & Tower Dampers
# ---------------------------------------------------------------------------
P = PartBuilder("reactor_core", origin=(RX, RY, B0 + 2.68))
P.add_cyl((RX, RY, B0 + 2.68), 0.44, 0.42, 0.72, 12, "frg_amber_glow")
P.add_cyl((RX, RY, B0 + 3.06), 0.35, 0.28, 0.10, 12, "frg_core_hot")
for k in range(6):
    ang = radians(k * 60)
    P.add_box((RX + cos(ang) * 0.44, RY + sin(ang) * 0.44, B0 + 2.68), (0.08, 0.11, 0.74), "Heraldic_Brass", Matrix.Rotation(ang, 4, "Z"), 0.008)
P.add_cyl((RX, RY, B0 + 2.68), 0.48, 0.48, 0.08, 12, "Heraldic_Brass")
reactor_core = P.finish(C)

# Sleek Art Deco rotating plasma-tempering crown ring + rich orange thermal lens (replaces tall cone!)
P = PartBuilder("reactor_pulse", origin=(RX, RY, B0 + 3.12))
P.add_cyl((RX, RY, B0 + 3.24), 0.30, 0.16, 0.26, 8, "frg_fire")
P.add_cyl((RX, RY, B0 + 3.20), 0.20, 0.10, 0.18, 8, "frg_core_hot")
# 3 curved Art Deco brass plasma-containment vanes orbiting the molten crown during Research!
for k in range(3):
    ang = radians(k * 120)
    P.add_box(
        (RX + cos(ang) * 0.36, RY + sin(ang) * 0.36, B0 + 3.28),
        (0.06, 0.14, 0.34),
        "Heraldic_Brass",
        Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(radians(-18), 4, "Y"),
        0.008,
    )
    P.add_box(
        (RX + cos(ang) * 0.32, RY + sin(ang) * 0.32, B0 + 3.28),
        (0.03, 0.06, 0.24),
        "team_color_glow",
        Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(radians(-18), 4, "Y"),
    )
reactor_pulse = P.finish(C)

# Hinged Art Deco brass thermal exhaust dampers on upper Blast-Tower
for side_name, sgn in (("tower_damper_L", -1.0), ("tower_damper_R", 1.0)):
    piv = (TX + sgn * 0.56, TY + 0.10, 4.46)
    P = PartBuilder(side_name, origin=piv)
    P.add_box((piv[0] + sgn * 0.04, piv[1], piv[2] + 0.16), (0.10, 0.54, 0.44), "Heraldic_Brass", bevel=0.012)
    P.add_box((piv[0] + sgn * 0.07, piv[1], piv[2] + 0.16), (0.06, 0.40, 0.30), "Obsidian_Dark", bevel=0.008)
    P.finish(C)

# ---------------------------------------------------------------------------
# 6. EXTERIOR GUARDIANS: Two Sculpted Art Deco Dragon Statues + Ordnance Crates
# ---------------------------------------------------------------------------
dragon_statue_L = build_dragon_statue(C, "dragon_statue_L", (-1.18, -2.40, B0), yaw_deg=-26.0)
dragon_statue_R = build_dragon_statue(C, "dragon_statue_R", (1.18, -2.40, B0), yaw_deg=26.0)

# Twin miniature Sovereign Art Deco ordnance/armor crates on a timber loading pallet (front right)
CX, CY = 2.02, -1.58
P = PartBuilder("ordnance_crates", origin=(CX, CY, B0))
P.add_box((CX, CY, B0 + 0.04), (1.02, 0.66, 0.08), "Timber_Oak", bevel=0.01)
P.add_box((CX, CY, B0 + 0.02), (1.06, 0.70, 0.04), "Timber_Ebony", bevel=0.006)
for dx, dy, yaw_c in ((-0.23, 0.02, 5.0), (0.24, -0.02, -8.0)):
    rc = Matrix.Rotation(radians(yaw_c), 4, "Z")
    cpos = (CX + dx, CY + dy, B0 + 0.26)
    P.add_box(cpos, (0.38, 0.35, 0.36), "Ivory_Armor", rc, 0.016)
    P.add_box((cpos[0], cpos[1], cpos[2] + 0.16), (0.41, 0.38, 0.06), "Heraldic_Brass", rc, 0.01)
    P.add_box((cpos[0], cpos[1], cpos[2] - 0.15), (0.40, 0.37, 0.06), "Obsidian_Dark", rc, 0.01)
    P.add_box((cpos[0], cpos[1], cpos[2]), (0.40, 0.10, 0.14), "team_color", rc)
ordnance_crates = P.finish(C)

# ---------------------------------------------------------------------------
# 7. SCULPTED MULTI-TONGUE COAL BRAZIER FLAME, CHIMNEY GLOW, AND SMOKE PUFFS
# ---------------------------------------------------------------------------
P = PartBuilder("brazier_fire", origin=(BX, BY - 0.36, B0 + 0.68))
# Multi-tongue fiery orange-amber licking flames rising from coal bed (crisp faceted silhouettes!)
flame_specs = [
    (0.00, 0.00, 0.26, 0.18, 0.02, 0.44, 0.0, 0.0, "frg_fire"),
    (-0.14, -0.06, 0.20, 0.13, 0.02, 0.36, -12.0, 10.0, "frg_fire"),
    (0.14, -0.05, 0.22, 0.13, 0.02, 0.38, 14.0, -8.0, "frg_fire"),
    (0.02, 0.12, 0.19, 0.12, 0.02, 0.34, -8.0, -14.0, "frg_fire"),
    (-0.04, -0.02, 0.18, 0.10, 0.015, 0.28, 6.0, 6.0, "frg_core_hot"),
    (0.07, 0.03, 0.16, 0.09, 0.015, 0.24, -6.0, -8.0, "frg_core_hot"),
]
for fx, fy, fz, rb, rt, fh, rx_d, ry_d, fmat in flame_specs:
    P.add_cyl(
        (BX + fx, BY - 0.36 + fy, B0 + 0.66 + fz),
        rb, rt, fh, 5, fmat,
        Matrix.Rotation(radians(rx_d), 4, "X") @ Matrix.Rotation(radians(ry_d), 4, "Y"),
    )
brazier_fire = P.finish(C)

# Chimney stack molten glow flare (low tapered flame tongue inside flue rim)
P = PartBuilder("chimney_glow", origin=(TX, TY + 0.10, 5.34))
P.add_cyl((TX, TY + 0.10, 5.42), 0.26, 0.08, 0.22, 6, "frg_fire")
P.add_cyl((TX, TY + 0.10, 5.40), 0.15, 0.04, 0.16, 6, "frg_core_hot")
chimney_glow = P.finish(C)

# 8 chimney smoke puffs (named smoke_1..smoke_8 to preserve forge_model.tscn contract)
for k in range(8):
    sp = PartBuilder(f"smoke_{k + 1}", origin=(TX, TY + 0.10, 5.46))
    sp.add_ico((TX, TY + 0.10, 5.46), 0.30, (1.0, 1.0, 0.86), "frg_smoke", subdiv=2, smooth=True)
    sp.finish(C)

# ===========================================================================
# BUILD `forge_death_fx` COLLECTION
# ===========================================================================
FX = bpy.data.collections.new("forge_death_fx")
bpy.context.scene.collection.children.link(FX)

P = PartBuilder("Flash_Forge", origin=(0.0, 0.0, 1.6))
P.add_ico((0.0, 0.0, 1.6), 1.35, (1.1, 1.1, 0.9), "frg_core_hot", subdiv=2, smooth=True)
P.finish(FX)

for k in range(6):
    ang = k * 2.0 * pi / 6.0 + 0.25
    r = random.uniform(0.5, 1.8)
    fp = PartBuilder(f"fx_fire_{k + 1}", origin=(cos(ang) * r, sin(ang) * r, random.uniform(0.6, 2.2)))
    fp.add_ico(fp.origin, random.uniform(0.45, 0.85), (1.0, 1.0, 1.25), "frg_fire", subdiv=1, smooth=False)
    fp.finish(FX)

for k in range(8):
    ang = k * 2.0 * pi / 8.0
    r = random.uniform(0.4, 2.2)
    sp = PartBuilder(f"fx_smoke_{k + 1}", origin=(cos(ang) * r, sin(ang) * r, random.uniform(0.9, 2.8)))
    sp.add_ico(sp.origin, random.uniform(0.55, 0.95), (1.05, 1.05, 0.85), "frg_smoke", subdiv=2, smooth=True)
    sp.finish(FX)

debris_mats = ["Obsidian_Dark", "Ivory_Armor", "Heraldic_Brass", "Dragon_Bronze", "Obsidian_Roof"]
for k in range(14):
    ang = k * 2.0 * pi / 14.0
    r = random.uniform(0.3, 2.1)
    dp = PartBuilder(f"fx_debris_{k + 1}", origin=(cos(ang) * r, sin(ang) * r, random.uniform(0.8, 3.2)))
    dp.add_box(
        dp.origin,
        (random.uniform(0.18, 0.44), random.uniform(0.14, 0.36), random.uniform(0.10, 0.28)),
        debris_mats[k % len(debris_mats)],
        bevel=0.012,
    )
    dp.finish(FX)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_mainfile(filepath=OUT)
total_tris = sum(len(o.data.polygons) * 2 for o in C.all_objects if o.type == "MESH")
print(f"SAVED {OUT} ({len(C.all_objects)} forge objects, ~{total_tris} tris; {len(FX.all_objects)} death_fx objects)")
