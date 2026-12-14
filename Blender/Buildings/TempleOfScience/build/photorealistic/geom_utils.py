"""Geometry helpers for photorealistic Temple of Science industrial architecture."""

from __future__ import annotations

import math
from typing import Sequence

import bmesh
import bpy
from mathutils import Matrix, Vector as V


C8 = math.cos(math.radians(22.5))


def oct_verts(apothem: float, z: float) -> list[V]:
    """8 vertices of a regular octagon whose flat faces face cardinals (-Y, +X, +Y, -X) and 45-deg diagonals."""
    r = apothem / C8
    pts = []
    for k in range(8):
        a = math.radians(-90.0 + 45.0 * k + 22.5)
        pts.append(V((r * math.cos(a), r * math.sin(a), z)))
    return pts


class PartBuilder:
    """High-precision multi-material BMesh builder for industrial beveled geometry, pipes, rivets, and arcs."""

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
        bevel: float = 0.007,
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
        bevel: float = 0.007,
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
        bevel: float = 0.007,
        segments: int = 2,
        rot_z: float = 0.0,
    ) -> None:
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
                sub, geom=sub.edges[:], offset=bevel, segments=segments,
                profile=0.5, affect="EDGES", clamp_overlap=True,
            )
        self._append_bm(sub, mat, smooth=False, recalc=False)

    def add_oct_frustum(
        self,
        a0: float,
        a1: float,
        z0: float,
        z1: float,
        mat: str,
        bevel: float = 0.008,
        segments: int = 2,
    ) -> None:
        """Regular octagonal frustum (flat face 0 facing -Y) from z0 (apothem a0) to z1 (apothem a1)."""
        sub = bmesh.new()
        bot = [sub.verts.new(p) for p in oct_verts(a0, z0)]
        top = [sub.verts.new(p) for p in oct_verts(a1, z1)]
        sub.faces.new(list(reversed(bot)))
        sub.faces.new(top)
        for i in range(8):
            j = (i + 1) % 8
            sub.faces.new([bot[i], bot[j], top[j], top[i]])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub, geom=sub.edges[:], offset=bevel, segments=segments,
                profile=0.5, affect="EDGES", clamp_overlap=True,
            )
        self._append_bm(sub, mat, smooth=False, recalc=False)

    def add_oct_hollow_ring(
        self,
        a_in0: float,
        a_out0: float,
        a_in1: float,
        a_out1: float,
        z0: float,
        z1: float,
        mat: str,
        bevel: float = 0.006,
    ) -> None:
        """Hollow octagonal parapet/cornice ring."""
        sub = bmesh.new()
        in_b = [sub.verts.new(p) for p in oct_verts(a_in0, z0)]
        out_b = [sub.verts.new(p) for p in oct_verts(a_out0, z0)]
        in_t = [sub.verts.new(p) for p in oct_verts(a_in1, z1)]
        out_t = [sub.verts.new(p) for p in oct_verts(a_out1, z1)]
        for i in range(8):
            j = (i + 1) % 8
            sub.faces.new([out_b[i], out_b[j], out_t[j], out_t[i]])
            sub.faces.new([in_b[j], in_b[i], in_t[i], in_t[j]])
            sub.faces.new([in_t[i], out_t[i], out_t[j], in_t[j]])
            sub.faces.new([out_b[i], in_b[i], in_b[j], out_b[j]])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub, geom=sub.edges[:], offset=bevel, segments=1,
                profile=0.5, affect="EDGES", clamp_overlap=True,
            )
        self._append_bm(sub, mat, smooth=False, recalc=False)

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
        bevel: float = 0.004,
        smooth: bool = False,
        rot: Matrix | None = None,
        center_z_pivot: float | None = None,
    ) -> None:
        """Hollow machined circular ring (optionally rotated in 3D for armillary gyro rings!)."""
        sub = bmesh.new()
        cx, cy = center_xy
        cz = 0.5 * (z0 + z1) if center_z_pivot is None else center_z_pivot
        in_b, out_b, in_t, out_t = [], [], [], []
        for i in range(segs):
            a = (2.0 * math.pi * i) / segs
            ca, sa = math.cos(a), math.sin(a)
            for lst, r, z in (
                (in_b, r_in, z0),
                (out_b, r_out, z0),
                (in_t, r_in, z1),
                (out_t, r_out, z1),
            ):
                p = V((r * ca, r * sa, z - cz))
                if rot is not None:
                    p = rot @ p
                lst.append(sub.verts.new(p + V((cx, cy, cz))))
        for i in range(segs):
            j = (i + 1) % segs
            sub.faces.new([in_t[i], out_t[i], out_t[j], in_t[j]])
            sub.faces.new([out_b[i], in_b[i], in_b[j], out_b[j]])
            sub.faces.new([out_b[i], out_b[j], out_t[j], out_t[i]])
            sub.faces.new([in_b[j], in_b[i], in_t[i], in_t[j]])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        if bevel > 0.0:
            bmesh.ops.bevel(
                sub, geom=sub.edges[:], offset=bevel, segments=2,
                profile=0.5, affect="EDGES", clamp_overlap=True,
            )
        self._append_bm(sub, mat, smooth=smooth, recalc=False)

    def add_pipe_path(
        self,
        pts: Sequence[V],
        radius: float,
        segs: int,
        mat: str,
        flange_indices: Sequence[int] = (),
        flange_mat: str = "Riveted_Gunmetal",
    ) -> None:
        """Sweep a smooth pressurized industrial pipe along a 3D centerline with bolted coupling flanges!"""
        sub = bmesh.new()
        rings = []
        n = len(pts)
        prev_up = V((0.0, 0.0, 1.0))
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
            ring = []
            for s in range(segs):
                a = (2.0 * math.pi * s) / segs
                ring.append(sub.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * radius))
            rings.append(ring)

        for i in range(n - 1):
            r0, r1 = rings[i], rings[i + 1]
            for s in range(segs):
                s2 = (s + 1) % segs
                sub.faces.new([r0[s], r0[s2], r1[s2], r1[s]])
        sub.faces.new(list(reversed(rings[0])))
        sub.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        self._append_bm(sub, mat, smooth=True, recalc=False)

        # Add bolted flange coupling collars at specified stations along the pipe!
        for fi in flange_indices:
            if 0 <= fi < n:
                p = pts[fi]
                if fi == 0:
                    t = (pts[1] - pts[0]).normalized()
                elif fi == n - 1:
                    t = (pts[-1] - pts[-2]).normalized()
                else:
                    t = ((pts[fi] - pts[fi - 1]).normalized() + (pts[fi + 1] - pts[fi]).normalized()).normalized()
                rot = t.to_track_quat("Z", "Y").to_matrix().to_4x4()
                self.add_cylinder(p, radius * 1.32, radius * 1.32, 0.075, segs, flange_mat, rot=rot, smooth=True, bevel=0.006)
                self.add_cylinder(p, radius * 1.18, radius * 1.18, 0.125, segs, mat, rot=rot, smooth=True, bevel=0.004)

    def add_rivet(self, pos: Sequence[float] | V, normal: V, radius: float = 0.020, height: float = 0.016, mat: str = "Riveted_Gunmetal") -> None:
        """Crisp 3D industrial dome-head rivet/bolt seated on a surface normal."""
        rot = normal.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        self.add_cylinder(V(pos) + normal.normalized() * (height * 0.4), radius, radius * 0.72, height, 6, mat, rot=rot, smooth=False)

    def add_uvsphere(
        self,
        center: Sequence[float] | V,
        radius: float,
        u_segs: int,
        v_segs: int,
        mat: str,
        smooth: bool = True,
    ) -> None:
        sub = bmesh.new()
        bmesh.ops.create_uvsphere(sub, u_segments=u_segs, v_segments=v_segs, radius=radius, matrix=Matrix.Translation(V(center)))
        bmesh.ops.recalc_face_normals(sub, faces=sub.faces[:])
        self._append_bm(sub, mat, smooth=smooth, recalc=False)

    def add_lightning_arc(self, pts: Sequence[V], radius: float, mat: str) -> None:
        """Thin jagged 3D crackling plasma filament tube."""
        self.add_pipe_path(pts, radius, 6, mat)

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
