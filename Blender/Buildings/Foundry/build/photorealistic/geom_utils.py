"""BMesh Procedural Geometry Utilities for the Photorealistic Cyborg Foundry."""

from __future__ import annotations

import math
from typing import Iterable

import bpy
import bmesh
from mathutils import Matrix, Vector as V


class PartBuilder:
    """Builds clean multi-material local-space BMesh geometry around an explicit object origin/transform."""

    def __init__(self, name: str, origin: tuple[float, float, float] = (0.0, 0.0, 0.0), world_rot: Matrix | None = None) -> None:
        self.name = name
        self.origin = V(origin)
        self.world_rot = world_rot if world_rot is not None else Matrix.Identity(4)
        self.inv_world = (Matrix.Translation(self.origin) @ self.world_rot).inverted()
        self.bm = bmesh.new()
        self.mat_names: list[str] = []
        self._mat_index: dict[str, int] = {}

    def mat_idx(self, mat_name: str) -> int:
        idx = self._mat_index.get(mat_name)
        if idx is None:
            idx = len(self.mat_names)
            self.mat_names.append(mat_name)
            self._mat_index[mat_name] = idx
        return idx

    def _merge_tmp(self, bm_tmp: bmesh.types.BMesh, mat_name: str, smooth: bool) -> None:
        # Convert from world space into object's local pivot space!
        bmesh.ops.transform(bm_tmp, matrix=self.inv_world, verts=bm_tmp.verts)
        m_idx = self.mat_idx(mat_name)
        vmap = {v: self.bm.verts.new(v.co) for v in bm_tmp.verts}
        for f in bm_tmp.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.material_index = m_idx
                nf.smooth = smooth
            except ValueError:
                pass
        bm_tmp.free()

    def add_box(
        self,
        center: Iterable[float],
        size: Iterable[float],
        mat: str,
        rot: Matrix | None = None,
        bevel: float = 0.0,
        bevel_segs: int = 2,
        smooth: bool = False,
    ) -> None:
        sx, sy, sz = size
        if sx <= 1e-6 or sy <= 1e-6 or sz <= 1e-6:
            return
        xf = Matrix.Translation(V(center)) @ (rot if rot is not None else Matrix.Identity(4))
        bm_tmp = bmesh.new()
        bmesh.ops.create_cube(bm_tmp, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1.0)))
        if bevel > 1e-5:
            b = min(bevel, 0.42 * min(sx, sy, sz))
            bmesh.ops.bevel(bm_tmp, geom=list(bm_tmp.edges), offset=b, offset_type="OFFSET", segments=bevel_segs, profile=0.5, affect="EDGES", clamp_overlap=True)
        bmesh.ops.transform(bm_tmp, matrix=xf, verts=bm_tmp.verts)
        self._merge_tmp(bm_tmp, mat, smooth)

    def add_beam(
        self,
        p0: Iterable[float],
        p1: Iterable[float],
        w: float,
        h: float,
        mat: str,
        bevel: float = 0.008,
        smooth: bool = False,
    ) -> None:
        a, b = V(p0), V(p1)
        vec = b - a
        ln = vec.length
        if ln < 1e-5:
            return
        mid = 0.5 * (a + b)
        z_ax = vec.normalized()
        ref = V((0.0, 0.0, 1.0)) if abs(z_ax.z) < 0.95 else V((1.0, 0.0, 0.0))
        x_ax = ref.cross(z_ax).normalized()
        y_ax = z_ax.cross(x_ax).normalized()
        rot = Matrix((
            (x_ax.x, y_ax.x, z_ax.x, 0.0),
            (x_ax.y, y_ax.y, z_ax.y, 0.0),
            (x_ax.z, y_ax.z, z_ax.z, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        ))
        self.add_box(mid, (w, h, ln), mat, rot=rot, bevel=bevel, smooth=smooth)

    def add_cylinder(
        self,
        p0: Iterable[float],
        p1: Iterable[float],
        r0: float,
        r1: float | None = None,
        segs: int = 18,
        mat: str = "Riveted_Gunmetal",
        smooth: bool = True,
    ) -> None:
        a, b = V(p0), V(p1)
        vec = b - a
        ln = vec.length
        if ln <= 1e-6:
            return
        if r1 is None:
            r1 = r0
        q = V((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())
        xf = Matrix.Translation(0.5 * (a + b)) @ q.to_matrix().to_4x4()
        bm_tmp = bmesh.new()
        bmesh.ops.create_cone(bm_tmp, cap_ends=True, cap_tris=False, segments=segs, radius1=max(r0, 1e-4), radius2=max(r1, 1e-4), depth=ln)
        bmesh.ops.transform(bm_tmp, matrix=xf, verts=bm_tmp.verts)
        self._merge_tmp(bm_tmp, mat, smooth)

    def add_ring(
        self,
        cx: float,
        cy: float,
        r_in: float,
        r_out: float,
        z0: float,
        z1: float,
        segs: int,
        mat: str,
        smooth: bool = True,
        bevel: float = 0.0,
    ) -> None:
        """Build a clean hollow cylindrical ring wall (for crucible walls, copper induction coils, flanges)."""
        bm_tmp = bmesh.new()
        v_ib = [bm_tmp.verts.new((cx + r_in * math.cos(2 * math.pi * i / segs), cy + r_in * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
        v_ob = [bm_tmp.verts.new((cx + r_out * math.cos(2 * math.pi * i / segs), cy + r_out * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
        v_ot = [bm_tmp.verts.new((cx + r_out * math.cos(2 * math.pi * i / segs), cy + r_out * math.sin(2 * math.pi * i / segs), z1)) for i in range(segs)]
        v_it = [bm_tmp.verts.new((cx + r_in * math.cos(2 * math.pi * i / segs), cy + r_in * math.sin(2 * math.pi * i / segs), z1)) for i in range(segs)]
        for i in range(segs):
            j = (i + 1) % segs
            bm_tmp.faces.new((v_ob[i], v_ob[j], v_ot[j], v_ot[i]))  # outer wall
            bm_tmp.faces.new((v_it[i], v_it[j], v_ib[j], v_ib[i]))  # inner wall
            bm_tmp.faces.new((v_ot[i], v_ot[j], v_it[j], v_it[i]))  # top rim
            bm_tmp.faces.new((v_ib[i], v_ib[j], v_ob[j], v_ob[i]))  # bottom rim
        bmesh.ops.recalc_face_normals(bm_tmp, faces=bm_tmp.faces)
        if bevel > 1e-5:
            bmesh.ops.bevel(bm_tmp, geom=list(bm_tmp.edges), offset=bevel, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
        self._merge_tmp(bm_tmp, mat, smooth)

    def add_pipe(
        self,
        pts: list[tuple[float, float, float] | V],
        radius: float,
        segs: int = 12,
        mat: str = "Aged_Bronze_Conduit",
        smooth: bool = True,
    ) -> None:
        if len(pts) < 2:
            return
        wpts = [V(p) for p in pts]
        bm_tmp = bmesh.new()
        rings = []
        prev_u: V | None = None
        n = len(wpts)
        for i in range(n):
            if i == 0:
                t = (wpts[1] - wpts[0]).normalized()
            elif i == n - 1:
                t = (wpts[-1] - wpts[-2]).normalized()
            else:
                t0 = (wpts[i] - wpts[i - 1]).normalized()
                t1 = (wpts[i + 1] - wpts[i]).normalized()
                t = (t0 + t1)
                t = t.normalized() if t.length > 1e-5 else t0
            if prev_u is None:
                ref = V((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else V((1.0, 0.0, 0.0))
                u = t.cross(ref).normalized()
            else:
                u = prev_u - t * prev_u.dot(t)
                if u.length < 1e-5:
                    ref = V((0.0, 0.0, 1.0)) if abs(t.z) < 0.92 else V((1.0, 0.0, 0.0))
                    u = t.cross(ref).normalized()
                else:
                    u.normalize()
            v = t.cross(u).normalized()
            prev_u = u
            rings.append([bm_tmp.verts.new(wpts[i] + (u * math.cos(2 * math.pi * k / segs) + v * math.sin(2 * math.pi * k / segs)) * radius) for k in range(segs)])
        for i in range(n - 1):
            rA, rB = rings[i], rings[i + 1]
            for k in range(segs):
                kn = (k + 1) % segs
                bm_tmp.faces.new((rA[k], rA[kn], rB[kn], rB[k]))
        bm_tmp.faces.new(list(reversed(rings[0])))
        bm_tmp.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm_tmp, faces=bm_tmp.faces)
        self._merge_tmp(bm_tmp, mat, smooth)

    def add_prism(
        self,
        poly2d: list[tuple[float, float]],
        z0: float,
        z1: float,
        mat: str,
        rot: Matrix | None = None,
        offset: tuple[float, float, float] = (0.0, 0.0, 0.0),
        bevel: float = 0.0,
        smooth: bool = False,
    ) -> None:
        if len(poly2d) < 3:
            return
        bm_tmp = bmesh.new()
        vb = [bm_tmp.verts.new((x, y, z0)) for x, y in poly2d]
        vt = [bm_tmp.verts.new((x, y, z1)) for x, y in poly2d]
        bm_tmp.faces.new(list(reversed(vb)))
        bm_tmp.faces.new(vt)
        n = len(poly2d)
        for i in range(n):
            j = (i + 1) % n
            bm_tmp.faces.new((vb[i], vb[j], vt[j], vt[i]))
        bmesh.ops.recalc_face_normals(bm_tmp, faces=bm_tmp.faces)
        if bevel > 1e-5:
            bmesh.ops.bevel(bm_tmp, geom=list(bm_tmp.edges), offset=bevel, offset_type="OFFSET", segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
        xf = Matrix.Translation(V(offset)) @ (rot if rot is not None else Matrix.Identity(4))
        bmesh.ops.transform(bm_tmp, matrix=xf, verts=bm_tmp.verts)
        self._merge_tmp(bm_tmp, mat, smooth)

    def add_loft(self, rings_world: list[list[V]], mat: str, smooth: bool = False) -> None:
        bm_tmp = bmesh.new()
        vrings = [[bm_tmp.verts.new(p) for p in r] for r in rings_world]
        n = len(vrings[0])
        bm_tmp.faces.new(list(reversed(vrings[0])))
        bm_tmp.faces.new(vrings[-1])
        for ri in range(len(vrings) - 1):
            rA, rB = vrings[ri], vrings[ri + 1]
            for k in range(n):
                kn = (k + 1) % n
                bm_tmp.faces.new((rA[k], rA[kn], rB[kn], rB[k]))
        bmesh.ops.recalc_face_normals(bm_tmp, faces=bm_tmp.faces)
        self._merge_tmp(bm_tmp, mat, smooth)

    def add_cyborg_fang_emblem(
        self,
        center: Iterable[float],
        u_dir: Iterable[float],
        v_dir: Iterable[float],
        n_dir: Iterable[float],
        scale: float,
        thickness: float = 0.032,
        mat: str = "Black_Faction_Emblem",
        eye_mat: str = "Crimson_Optic",
    ) -> None:
        """Sculpt the sharp Cyborg Faction Fang crest (cohesive with Temple of Science & Depot!)."""
        c = V(center)
        u = V(u_dir).normalized()
        v = V(v_dir).normalized()
        n = V(n_dir).normalized()
        rot = Matrix((
            (u.x, v.x, n.x, 0.0),
            (u.y, v.y, n.y, 0.0),
            (u.z, v.z, n.z, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        ))
        fang_poly = [
            ( 0.00 * scale, -0.56 * scale),
            ( 0.16 * scale, -0.08 * scale),
            ( 0.56 * scale,  0.34 * scale),
            ( 0.28 * scale,  0.38 * scale),
            ( 0.12 * scale,  0.20 * scale),
            ( 0.00 * scale,  0.30 * scale),
            (-0.12 * scale,  0.20 * scale),
            (-0.28 * scale,  0.38 * scale),
            (-0.56 * scale,  0.34 * scale),
            (-0.16 * scale, -0.08 * scale),
        ]
        self.add_prism(fang_poly, -0.005, thickness, mat, rot=rot, offset=c)
        for sx in (-1.0, +1.0):
            eye_poly = [
                (sx * 0.05 * scale, 0.04 * scale),
                (sx * 0.22 * scale, 0.14 * scale),
                (sx * 0.17 * scale, 0.01 * scale),
            ]
            self.add_prism(eye_poly, thickness * 0.45, thickness + 0.009, eye_mat, rot=rot, offset=c)

    def build_object(
        self,
        mats: dict[str, bpy.types.Material],
        col: bpy.types.Collection,
        parent: bpy.types.Object | None = None,
    ) -> bpy.types.Object:
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for mn in self.mat_names:
            me.materials.append(mats[mn])
        obj = bpy.data.objects.new(self.name, me)
        world_xf = Matrix.Translation(self.origin) @ self.world_rot
        col.objects.link(obj)
        if parent is not None:
            bpy.context.view_layer.update()
            obj.parent = parent
            obj.matrix_basis = parent.matrix_world.inverted() @ world_xf
        else:
            obj.matrix_world = world_xf
        bpy.context.view_layer.update()
        return obj
