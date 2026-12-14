"""Geometry helpers for photorealistic Academy (Chapterhouse) architecture & sculpted 3D Dragon relief."""

from __future__ import annotations

import math
from typing import Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector as V


class PartBuilder:
    """High-precision multi-material BMesh builder supporting bullnose sweeps, lofted limbs, wings, and typography."""

    def __init__(self, name: str, origin: tuple[float, float, float] = (0.0, 0.0, 0.0)):
        self.name = name
        self.origin = V(origin)
        self.bm = bmesh.new()
        self.face_mats: list[str] = []

    def _to_local(self, p: V) -> V:
        return p - self.origin

    def _append_bm(self, sub: bmesh.types.BMesh, mat: str, smooth: bool = False, recalc: bool = True) -> None:
        if recalc and len(sub.faces) > 0:
            bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        vmap = {v: self.bm.verts.new(self._to_local(v.co)) for v in sub.verts}
        for f in sub.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.smooth = smooth
                self.face_mats.append(mat)
            except ValueError:
                pass
        sub.free()

    def add_box(
        self,
        center: Sequence[float] | V,
        size: Sequence[float] | V,
        mat: str,
        rot: Matrix | None = None,
        bevel: float = 0.006,
        segments: int = 2,
        smooth: bool = False,
    ) -> None:
        sub = bmesh.new()
        s = V(size)
        xf = Matrix.Translation(V(center)) @ (rot if rot else Matrix.Identity(4)) @ Matrix.Diagonal((s.x, s.y, s.z, 1.0))
        bmesh.ops.create_cube(sub, size=1.0, matrix=xf)
        if bevel > 0.0:
            b_amt = min(bevel, min(s.x, s.y, s.z) * 0.42)
            if b_amt > 1e-4:
                bmesh.ops.bevel(
                    sub, geom=sub.edges[:], offset=b_amt, segments=segments,
                    profile=0.5, affect="EDGES", clamp_overlap=True,
                )
        self._append_bm(sub, mat, smooth=smooth)

    def add_prism_xy(
        self,
        pts_xy: Sequence[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bevel: float = 0.006,
        segments: int = 2,
        smooth: bool = False,
    ) -> None:
        sub = bmesh.new()
        bot = [sub.verts.new((x, y, z0)) for x, y in pts_xy]
        top = [sub.verts.new((x, y, z1)) for x, y in pts_xy]
        n = len(pts_xy)
        sub.faces.new(list(reversed(bot)))
        sub.faces.new(top)
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new([bot[i], bot[j], top[j], top[i]])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub, geom=sub.edges[:], offset=bevel, segments=segments,
                profile=0.5, affect="EDGES", clamp_overlap=True,
            )
        self._append_bm(sub, mat, smooth=smooth, recalc=False)

    def add_prism_xz(
        self,
        pts_xz: Sequence[tuple[float, float]],
        y0: float,
        y1: float,
        mat: str,
        bevel: float = 0.006,
        segments: int = 2,
    ) -> None:
        sub = bmesh.new()
        f0 = [sub.verts.new((x, y0, z)) for x, z in pts_xz]
        f1 = [sub.verts.new((x, y1, z)) for x, z in pts_xz]
        n = len(pts_xz)
        sub.faces.new(f0)
        sub.faces.new(list(reversed(f1)))
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new([f0[i], f1[i], f1[j], f0[j]])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub, geom=sub.edges[:], offset=bevel, segments=segments,
                profile=0.5, affect="EDGES", clamp_overlap=True,
            )
        self._append_bm(sub, mat, smooth=False, recalc=False)

    def add_loft_xy(
        self,
        pts_bot: Sequence[tuple[float, float]],
        z0: float,
        pts_top: Sequence[tuple[float, float]],
        z1: float,
        mat: str,
        bevel: float = 0.006,
        segments: int = 2,
        smooth: bool = False,
    ) -> None:
        """Loft cleanly between two matching XY polygons at z0 and z1."""
        sub = bmesh.new()
        bot = [sub.verts.new((x, y, z0)) for x, y in pts_bot]
        top = [sub.verts.new((x, y, z1)) for x, y in pts_top]
        n = len(pts_bot)
        sub.faces.new(list(reversed(bot)))
        sub.faces.new(top)
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new([bot[i], bot[j], top[j], top[i]])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub, geom=sub.edges[:], offset=bevel, segments=segments,
                profile=0.5, affect="EDGES", clamp_overlap=True,
            )
        self._append_bm(sub, mat, smooth=smooth, recalc=False)

    def add_cylinder(
        self,
        center: Sequence[float] | V,
        r1: float,
        r2: float,
        depth: float,
        segs: int,
        mat: str,
        rot: Matrix | None = None,
        smooth: bool = True,
        bevel: float = 0.0,
    ) -> None:
        sub = bmesh.new()
        xf = Matrix.Translation(V(center)) @ (rot if rot else Matrix.Identity(4))
        bmesh.ops.create_cone(
            sub, cap_ends=True, cap_tris=False, segments=segs,
            radius1=r1, radius2=r2, depth=depth, matrix=xf,
        )
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub, geom=sub.edges[:], offset=bevel, segments=2,
                profile=0.5, affect="EDGES", clamp_overlap=True,
            )
        self._append_bm(sub, mat, smooth=smooth, recalc=False)

    def add_ring_xy(
        self,
        center_xy: tuple[float, float],
        r_in: float,
        r_out: float,
        z0: float,
        z1: float,
        segs: int,
        mat: str,
        bevel: float = 0.002,
    ) -> None:
        sub = bmesh.new()
        cx, cy = center_xy
        in_b, out_b, in_t, out_t = [], [], [], []
        for i in range(segs):
            a = (2.0 * math.pi * i) / segs
            ca, sa = math.cos(a), math.sin(a)
            in_b.append(sub.verts.new((cx + r_in * ca, cy + r_in * sa, z0)))
            out_b.append(sub.verts.new((cx + r_out * ca, cy + r_out * sa, z0)))
            in_t.append(sub.verts.new((cx + r_in * ca, cy + r_in * sa, z1)))
            out_t.append(sub.verts.new((cx + r_out * ca, cy + r_out * sa, z1)))
        for i in range(segs):
            j = (i + 1) % segs
            sub.faces.new([in_t[i], out_t[i], out_t[j], in_t[j]])
            sub.faces.new([out_b[i], in_b[i], in_b[j], out_b[j]])
            sub.faces.new([out_b[i], out_b[j], out_t[j], out_t[i]])
            sub.faces.new([in_b[j], in_b[i], in_t[i], in_t[j]])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub, geom=sub.edges[:], offset=bevel, segments=1,
                profile=0.5, affect="EDGES", clamp_overlap=True,
            )
        self._append_bm(sub, mat, smooth=False, recalc=False)

    def add_tapered_tube(
        self,
        pts: Sequence[V],
        radii: Sequence[float],
        segs: int,
        mat: str,
        squash_z: float = 1.0,
        smooth: bool = True,
        up_hint: V = V((0.0, 0.0, 1.0)),
    ) -> None:
        """Sweep a tapered sculpted 3D organic tube (ideal for dragon spine, neck, tail, wing-arms & ribs!)."""
        sub = bmesh.new()
        rings = []
        n = len(pts)
        prev_up = up_hint.normalized()
        for i in range(n):
            p = pts[i]
            if i == 0:
                t = (pts[1] - pts[0]).normalized()
            elif i == n - 1:
                t = (pts[-1] - pts[-2]).normalized()
            else:
                t = ((pts[i] - pts[i - 1]).normalized() + (pts[i + 1] - pts[i]).normalized()).normalized()
            if abs(t.dot(prev_up)) > 0.96:
                prev_up = V((1.0, 0.0, 0.0)) if abs(t.x) < 0.8 else V((0.0, 1.0, 0.0))
            u = t.cross(prev_up).normalized()
            v = u.cross(t).normalized()
            prev_up = v
            r = radii[i]
            if r < 1e-4:
                rings.append([sub.verts.new(p)])
            else:
                ring = []
                for s in range(segs):
                    a = (2.0 * math.pi * s) / segs
                    ring.append(sub.verts.new(p + u * (math.cos(a) * r) + v * (math.sin(a) * r * squash_z)))
                rings.append(ring)

        for i in range(n - 1):
            r0, r1 = rings[i], rings[i + 1]
            if len(r0) == segs and len(r1) == segs:
                for s in range(segs):
                    s2 = (s + 1) % segs
                    sub.faces.new([r0[s], r0[s2], r1[s2], r1[s]])
            elif len(r0) == segs and len(r1) == 1:
                for s in range(segs):
                    s2 = (s + 1) % segs
                    sub.faces.new([r0[s], r0[s2], r1[0]])
            elif len(r0) == 1 and len(r1) == segs:
                for s in range(segs):
                    s2 = (s + 1) % segs
                    sub.faces.new([r0[0], r1[s2], r1[s]])
        if len(rings[0]) == segs:
            sub.faces.new(list(reversed(rings[0])))
        if len(rings[-1]) == segs:
            sub.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        self._append_bm(sub, mat, smooth=smooth, recalc=False)

    def add_sculpted_sheet(
        self,
        grid_pts: Sequence[Sequence[V]],
        thickness: float,
        normal_dir: V,
        mat: str,
        smooth: bool = True,
    ) -> None:
        """Turn a curved 2D grid of 3D points into a watertight solid curved gilded sheet (ideal for dragon wing membranes!)."""
        sub = bmesh.new()
        rows = len(grid_pts)
        cols = len(grid_pts[0])
        n_off = normal_dir.normalized() * (thickness * 0.5)
        top_g = [[sub.verts.new(grid_pts[r][c] + n_off) for c in range(cols)] for r in range(rows)]
        bot_g = [[sub.verts.new(grid_pts[r][c] - n_off) for c in range(cols)] for r in range(rows)]
        for r in range(rows - 1):
            for c in range(cols - 1):
                sub.faces.new([top_g[r][c], top_g[r][c + 1], top_g[r + 1][c + 1], top_g[r + 1][c]])
                sub.faces.new([bot_g[r][c + 1], bot_g[r][c], bot_g[r + 1][c], bot_g[r + 1][c + 1]])
        # Stitch all 4 boundary edges cleanly
        for c in range(cols - 1):
            sub.faces.new([bot_g[0][c], bot_g[0][c + 1], top_g[0][c + 1], top_g[0][c]])
            sub.faces.new([top_g[-1][c], top_g[-1][c + 1], bot_g[-1][c + 1], bot_g[-1][c]])
        for r in range(rows - 1):
            sub.faces.new([top_g[r][0], top_g[r + 1][0], bot_g[r + 1][0], bot_g[r][0]])
            sub.faces.new([bot_g[r][-1], bot_g[r + 1][-1], top_g[r + 1][-1], top_g[r][-1]])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        self._append_bm(sub, mat, smooth=smooth, recalc=False)

    def build_object(
        self,
        mats: dict[str, bpy.types.Material],
        collection: bpy.types.Collection,
        parent: bpy.types.Object | None = None,
    ) -> bpy.types.Object:
        mesh = bpy.data.meshes.new(self.name)
        mat_order: list[str] = []
        mat_index: dict[str, int] = {}
        for mname in self.face_mats:
            if mname not in mat_index:
                mat_index[mname] = len(mat_order)
                mat_order.append(mname)
        self.bm.faces.ensure_lookup_table()
        for f, mname in zip(self.bm.faces, self.face_mats):
            f.material_index = mat_index[mname]
        self.bm.to_mesh(mesh)
        self.bm.free()
        for mname in mat_order:
            mesh.materials.append(mats[mname])
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        obj.location = self.origin
        collection.objects.link(obj)
        if parent is not None:
            obj.parent = parent
        return obj


def bullnose_wing_poly(cx: float, y_back: float, y_arc_center: float, half_w: float, segs: int = 16) -> list[tuple[float, float]]:
    """2D XY polygon of a streamlined Art Deco wing with rectangular back and smooth semicircular front bullnose!"""
    pts: list[tuple[float, float]] = [
        (cx + half_w, y_back),
        (cx - half_w, y_back),
    ]
    # Semicircle from left (-half_w) around front (-Y) to right (+half_w)
    for i in range(segs + 1):
        a = math.pi + (math.pi * i) / segs  # pi -> 2*pi (goes through -Y at 3*pi/2!)
        pts.append((cx + half_w * math.cos(a), y_arc_center + half_w * math.sin(a)))
    return pts


def rounded_rect_poly(cx: float, cy: float, half_w: float, half_d: float, r: float, segs: int = 5) -> list[tuple[float, float]]:
    """2D XY rounded-corner rectangle for streamlined Art Deco marquee canopies."""
    r = min(r, half_w * 0.9, half_d * 0.9)
    pts: list[tuple[float, float]] = []
    corners = [
        (cx + half_w - r, cy + half_d - r, 0.0, math.pi * 0.5),
        (cx - half_w + r, cy + half_d - r, math.pi * 0.5, math.pi),
        (cx - half_w + r, cy - half_d + r, math.pi, math.pi * 1.5),
        (cx + half_w - r, cy - half_d + r, math.pi * 1.5, math.pi * 2.0),
    ]
    for ccx, ccy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    return pts
