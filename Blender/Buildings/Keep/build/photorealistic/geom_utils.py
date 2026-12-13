"""Geometry construction utilities for high-detail photorealistic Keep architecture."""

from __future__ import annotations

import math
from typing import Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector as V


class PartBuilder:
    """High-precision BMesh builder supporting multi-material beveled architectural geometry."""

    def __init__(self, name: str, origin: tuple[float, float, float] = (0.0, 0.0, 0.0)):
        self.name = name
        self.origin = V(origin)
        self.bm = bmesh.new()
        self.face_mats: list[str] = []

    def _to_local(self, p: V) -> V:
        return p - self.origin

    def _append_bm(
        self,
        sub: bmesh.types.BMesh,
        mat: str,
        smooth: bool = False,
        recalc: bool = True,
    ) -> None:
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
        bevel: float = 0.008,
        segments: int = 2,
        smooth: bool = False,
    ) -> None:
        sub = bmesh.new()
        s = V(size)
        xf = Matrix.Translation(V(center)) @ (rot if rot else Matrix.Identity(4)) @ Matrix.Diagonal((s.x, s.y, s.z, 1.0))
        bmesh.ops.create_cube(sub, size=1.0, matrix=xf)
        if bevel > 0.0:
            max_b = min(s.x, s.y, s.z) * 0.42
            b_amt = min(bevel, max_b)
            if b_amt > 1e-4:
                bmesh.ops.bevel(
                    sub,
                    geom=sub.edges[:],
                    offset=b_amt,
                    segments=segments,
                    profile=0.5,
                    affect="EDGES",
                    clamp_overlap=True,
                )
        self._append_bm(sub, mat, smooth=smooth)

    def add_ashlar_pier(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        mat: str,
        course_h: float = 0.42,
        gap: float = 0.007,
        bevel: float = 0.012,
    ) -> None:
        """Build a stacked masonry pier with real physical horizontal ashlar mortar joints."""
        total_h = z1 - z0
        n = max(1, int(round(total_h / course_h)))
        dz = total_h / n
        cx = 0.5 * (x0 + x1)
        cy = 0.5 * (y0 + y1)
        sx = abs(x1 - x0)
        sy = abs(y1 - y0)
        # Inner solid core slightly inset so mortar grooves have real dark depth and zero light leaks
        if sx > 0.04 and sy > 0.04:
            self.add_box(
                (cx, cy, 0.5 * (z0 + z1)),
                (sx - 0.025, sy - 0.025, total_h - 0.01),
                "Travertine_Plinth",
                bevel=0.0,
            )
        for i in range(n):
            cz0 = z0 + i * dz + (gap * 0.5 if i > 0 else 0.0)
            cz1 = z0 + (i + 1) * dz - (gap * 0.5 if i < n - 1 else 0.0)
            if cz1 - cz0 > 0.01:
                self.add_box(
                    (cx, cy, 0.5 * (cz0 + cz1)),
                    (sx, sy, cz1 - cz0),
                    mat,
                    bevel=bevel,
                    segments=2,
                )

    def add_prism_xy(
        self,
        pts_xy: Sequence[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        bevel: float = 0.008,
        segments: int = 2,
        smooth: bool = False,
        rot_z: float = 0.0,
        pivot_xy: tuple[float, float] = (0.0, 0.0),
    ) -> None:
        """Extrude a 2D XY polygon vertically from z0 to z1 with optional bevel."""
        sub = bmesh.new()
        px, py = pivot_xy
        ca, sa = math.cos(rot_z), math.sin(rot_z)

        def xf_pt(x: float, y: float) -> tuple[float, float]:
            dx, dy = x - px, y - py
            return (px + dx * ca - dy * sa, py + dx * sa + dy * ca)

        bot = [sub.verts.new((xf_pt(x, y)[0], xf_pt(x, y)[1], z0)) for x, y in pts_xy]
        top = [sub.verts.new((xf_pt(x, y)[0], xf_pt(x, y)[1], z1)) for x, y in pts_xy]
        n = len(pts_xy)
        sub.faces.new(list(reversed(bot)))
        sub.faces.new(top)
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new([bot[i], bot[j], top[j], top[i]])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub,
                geom=sub.edges[:],
                offset=bevel,
                segments=segments,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
        self._append_bm(sub, mat, smooth=smooth, recalc=False)

    def add_prism_xz(
        self,
        pts_xz: Sequence[tuple[float, float]],
        y0: float,
        y1: float,
        mat: str,
        bevel: float = 0.008,
        segments: int = 2,
        smooth: bool = False,
        rot_z: float = 0.0,
    ) -> None:
        """Extrude a 2D XZ elevation profile along Y from y0 to y1 (optionally rotated around Z)."""
        sub = bmesh.new()
        ca, sa = math.cos(rot_z), math.sin(rot_z)

        def xf(x: float, y: float, z: float) -> tuple[float, float, float]:
            if rot_z == 0.0:
                return (x, y, z)
            return (x * ca - y * sa, x * sa + y * ca, z)

        f0 = [sub.verts.new(xf(x, y0, z)) for x, z in pts_xz]
        f1 = [sub.verts.new(xf(x, y1, z)) for x, z in pts_xz]
        n = len(pts_xz)
        sub.faces.new(f0)
        sub.faces.new(list(reversed(f1)))
        for i in range(n):
            j = (i + 1) % n
            sub.faces.new([f0[i], f1[i], f1[j], f0[j]])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub,
                geom=sub.edges[:],
                offset=bevel,
                segments=segments,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
        self._append_bm(sub, mat, smooth=smooth, recalc=False)

    def add_frustum_oct(
        self,
        center_xy: tuple[float, float],
        z0: float,
        z1: float,
        rx0: float,
        ry0: float,
        chamfer0: float,
        rx1: float,
        ry1: float,
        chamfer1: float,
        mat: str,
        bevel: float = 0.008,
        segments: int = 2,
        smooth: bool = False,
    ) -> None:
        """Chamfered rectangle (octagon) lofted cleanly from z0 to z1."""
        cx, cy = center_xy

        def ring(rx: float, ry: float, ch: float, z: float) -> list[tuple[float, float, float]]:
            c = min(ch, rx * 0.9, ry * 0.9)
            return [
                (cx - rx + c, cy - ry, z),
                (cx + rx - c, cy - ry, z),
                (cx + rx, cy - ry + c, z),
                (cx + rx, cy + ry - c, z),
                (cx + rx - c, cy + ry, z),
                (cx - rx + c, cy + ry, z),
                (cx - rx, cy + ry - c, z),
                (cx - rx, cy - ry + c, z),
            ]

        sub = bmesh.new()
        b_pts = [sub.verts.new(p) for p in ring(rx0, ry0, chamfer0, z0)]
        t_pts = [sub.verts.new(p) for p in ring(rx1, ry1, chamfer1, z1)]
        sub.faces.new(list(reversed(b_pts)))
        sub.faces.new(t_pts)
        for i in range(8):
            j = (i + 1) % 8
            sub.faces.new([b_pts[i], b_pts[j], t_pts[j], t_pts[i]])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub,
                geom=sub.edges[:],
                offset=bevel,
                segments=segments,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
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
            sub,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=r1,
            radius2=r2,
            depth=depth,
            matrix=xf,
        )
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub,
                geom=sub.edges[:],
                offset=bevel,
                segments=2,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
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
        rot_offset: float = 0.0,
        bevel: float = 0.004,
        smooth: bool = False,
    ) -> None:
        """Hollow circular/polygonal ring extruded vertically from z0 to z1."""
        sub = bmesh.new()
        cx, cy = center_xy
        in_b, out_b, in_t, out_t = [], [], [], []
        for i in range(segs):
            a = rot_offset + (2.0 * math.pi * i) / segs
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
                sub,
                geom=sub.edges[:],
                offset=bevel,
                segments=1,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
        self._append_bm(sub, mat, smooth=smooth, recalc=False)

    def add_arch_frame_xz(
        self,
        half_w_in: float,
        h_straight_in: float,
        h_top_in: float,
        chamfer_in: float,
        thickness: float,
        y0: float,
        y1: float,
        mat: str,
        z_base: float = 0.0,
        bevel: float = 0.008,
        rot_z: float = 0.0,
    ) -> None:
        """Build a solid chamfered-top octagonal arch surround (no thin gaps, proper miters)."""
        # Inner profile (7 points, open at bottom z_base)
        in_pts = [
            (-half_w_in, z_base),
            (-half_w_in, h_straight_in),
            (-half_w_in + chamfer_in, h_top_in),
            (half_w_in - chamfer_in, h_top_in),
            (half_w_in, h_straight_in),
            (half_w_in, z_base),
        ]
        # Outer profile offset outward by thickness
        diag = thickness * 0.41421356
        out_pts = [
            (-half_w_in - thickness, z_base),
            (-half_w_in - thickness, h_straight_in + diag),
            (-half_w_in + chamfer_in - diag, h_top_in + thickness),
            (half_w_in - chamfer_in + diag, h_top_in + thickness),
            (half_w_in + thickness, h_straight_in + diag),
            (half_w_in + thickness, z_base),
        ]
        # Build 5 clean mitered quad segments around the arch
        for i in range(5):
            poly = [in_pts[i], out_pts[i], out_pts[i + 1], in_pts[i + 1]]
            self.add_prism_xz(poly, y0, y1, mat, bevel=bevel, segments=2, rot_z=rot_z)

    def add_chevron_xz(
        self,
        cx: float,
        cz: float,
        half_w: float,
        drop_h: float,
        bar_h: float,
        y0: float,
        y1: float,
        mat: str,
        bevel: float = 0.005,
        rot_z: float = 0.0,
    ) -> None:
        """Crisp 3D downward-pointing V-chevron emblem in XZ extruded along Y."""
        poly = [
            (cx - half_w, cz),
            (cx, cz - drop_h),
            (cx + half_w, cz),
            (cx + half_w, cz + bar_h),
            (cx, cz - drop_h + bar_h),
            (cx - half_w, cz + bar_h),
        ]
        self.add_prism_xz(poly, y0, y1, mat, bevel=bevel, segments=2, rot_z=rot_z)

    def add_lofted_feather(
        self,
        pts_spine: Sequence[V],
        widths: Sequence[float],
        thicknesses: Sequence[float],
        mat: str,
        mirror_x: bool = False,
    ) -> None:
        """Sculpt a genuine 3D curved feather with raised central rachis ridge and beveled vane."""
        sub = bmesh.new()
        rings = []
        n_s = len(pts_spine)

        def m(v: V) -> V:
            return V((-v.x, v.y, v.z)) if mirror_x else v

        for i in range(n_s):
            p = pts_spine[i]
            if i == 0:
                tang = (pts_spine[1] - pts_spine[0]).normalized()
            elif i == n_s - 1:
                tang = (pts_spine[-1] - pts_spine[-2]).normalized()
            else:
                tang = (pts_spine[i + 1] - pts_spine[i - 1]).normalized()
            # Front outward normal is roughly -Y
            fwd = V((0.0, -1.0, 0.0))
            side = tang.cross(fwd)
            if side.length < 1e-4:
                side = V((0.0, 0.0, 1.0))
            else:
                side.normalize()
            out = side.cross(tang).normalized()
            if out.y > 0.0:
                out = -out

            w = widths[i]
            t = thicknesses[i]
            if w < 1e-4:
                tip = sub.verts.new(m(p))
                rings.append([tip])
            else:
                # Diamond/beveled 6-vert cross-section: raised central ridge front + flat back
                v_top = sub.verts.new(m(p + side * w))
                v_fr_t = sub.verts.new(m(p + side * (w * 0.35) + out * (t * 0.85)))
                v_ridge = sub.verts.new(m(p + out * (t * 1.35)))
                v_fr_b = sub.verts.new(m(p - side * (w * 0.35) + out * (t * 0.85)))
                v_bot = sub.verts.new(m(p - side * w))
                v_back = sub.verts.new(m(p - out * (t * 0.35)))
                rings.append([v_top, v_fr_t, v_ridge, v_fr_b, v_bot, v_back])

        # Connect consecutive rings
        for i in range(n_s - 1):
            r0 = rings[i]
            r1 = rings[i + 1]
            if len(r0) == 6 and len(r1) == 6:
                for k in range(6):
                    k2 = (k + 1) % 6
                    sub.faces.new([r0[k], r0[k2], r1[k2], r1[k]])
            elif len(r0) == 6 and len(r1) == 1:
                for k in range(6):
                    k2 = (k + 1) % 6
                    sub.faces.new([r0[k], r0[k2], r1[0]])
            elif len(r0) == 1 and len(r1) == 6:
                for k in range(6):
                    k2 = (k + 1) % 6
                    sub.faces.new([r0[0], r1[k2], r1[k]])

        # Cap base if 6 verts
        if len(rings[0]) == 6:
            sub.faces.new(list(reversed(rings[0])))
        if len(rings[-1]) == 6:
            sub.faces.new(rings[-1])

        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        self._append_bm(sub, mat, smooth=True, recalc=False)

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
