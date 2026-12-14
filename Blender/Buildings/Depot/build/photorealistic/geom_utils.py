"""BMesh Procedural Geometry Utilities for the Photorealistic Cyborg Depot & Depot Truck."""

from __future__ import annotations

import math
from typing import Iterable

import bpy
import bmesh
from mathutils import Matrix, Vector as V


class PartBuilder:
    """Accumulates multi-material high-detail bmesh geometry into a single clean local-space mesh."""

    def __init__(self, name: str, origin: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> None:
        self.name = name
        self.origin = V(origin)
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

    def _to_local(self, pt: Iterable[float]) -> V:
        return V(pt) - self.origin

    def add_box(
        self,
        center: Iterable[float],
        size: Iterable[float],
        mat: str,
        rot: Matrix | None = None,
        bevel: float = 0.0,
        bevel_segs: int = 2,
        smooth: bool = False,
        local: bool = True,
    ) -> None:
        """Add an optionally rotated, beveled box. If local=True, center is already in object-local space."""
        sx, sy, sz = size
        if sx <= 1e-6 or sy <= 1e-6 or sz <= 1e-6:
            return
        pos = V(center) if local else self._to_local(center)
        xf = Matrix.Translation(pos)
        if rot is not None:
            xf = xf @ rot
        sc = Matrix.Diagonal((sx, sy, sz, 1.0))

        bm_tmp = bmesh.new()
        bmesh.ops.create_cube(bm_tmp, size=1.0, matrix=sc)
        if bevel > 1e-5:
            b = min(bevel, 0.42 * min(sx, sy, sz))
            bmesh.ops.bevel(
                bm_tmp,
                geom=list(bm_tmp.edges),
                offset=b,
                offset_type="OFFSET",
                segments=bevel_segs,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )
        bmesh.ops.transform(bm_tmp, matrix=xf, verts=bm_tmp.verts)
        self._merge_tmp(bm_tmp, mat, smooth)

    def add_cylinder(
        self,
        p0: Iterable[float],
        p1: Iterable[float],
        r0: float,
        r1: float | None = None,
        segs: int = 16,
        mat: str = "Riveted_Gunmetal",
        smooth: bool = True,
        cap_ends: bool = True,
        local: bool = True,
    ) -> None:
        a = V(p0) if local else self._to_local(p0)
        b = V(p1) if local else self._to_local(p1)
        vec = b - a
        length = vec.length
        if length <= 1e-6:
            return
        if r1 is None:
            r1 = r0
        mid = 0.5 * (a + b)
        quat = V((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())
        xf = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()

        bm_tmp = bmesh.new()
        bmesh.ops.create_cone(
            bm_tmp,
            cap_ends=cap_ends,
            cap_tris=False,
            segments=segs,
            radius1=max(r0, 1e-5),
            radius2=max(r1, 1e-5),
            depth=length,
        )
        bmesh.ops.transform(bm_tmp, matrix=xf, verts=bm_tmp.verts)
        self._merge_tmp(bm_tmp, mat, smooth)

    def add_pipe(
        self,
        pts: list[tuple[float, float, float] | V],
        radius: float,
        segs: int = 12,
        mat: str = "Aged_Bronze_Conduit",
        smooth: bool = True,
        cap: bool = True,
        local: bool = True,
    ) -> None:
        """Sweep a continuous bent pipe through points with smooth mitered joints."""
        if len(pts) < 2:
            return
        lpts = [V(p) if local else self._to_local(p) for p in pts]
        self.add_tapered_tube(lpts, [radius] * len(lpts), segs=segs, mat=mat, smooth=smooth, cap=cap, local=True)

    def add_tapered_tube(
        self,
        pts: list[tuple[float, float, float] | V],
        radii: list[float],
        segs: int = 12,
        mat: str = "Riveted_Gunmetal",
        smooth: bool = True,
        cap: bool = True,
        local: bool = True,
    ) -> None:
        if len(pts) < 2:
            return
        lpts = [V(p) if local else self._to_local(p) for p in pts]
        bm_tmp = bmesh.new()
        rings: list[list[bmesh.types.BMVert]] = []
        n = len(lpts)
        prev_u: V | None = None
        for i in range(n):
            if i == 0:
                t = (lpts[1] - lpts[0]).normalized()
            elif i == n - 1:
                t = (lpts[-1] - lpts[-2]).normalized()
            else:
                t0 = (lpts[i] - lpts[i - 1]).normalized()
                t1 = (lpts[i + 1] - lpts[i]).normalized()
                t = (t0 + t1)
                t = t.normalized() if t.length > 1e-6 else t0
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
            r = max(radii[i], 1e-4)
            ring = []
            for k in range(segs):
                a = 2.0 * math.pi * k / segs
                co = lpts[i] + (u * math.cos(a) + v * math.sin(a)) * r
                ring.append(bm_tmp.verts.new(co))
            rings.append(ring)

        for i in range(n - 1):
            rA, rB = rings[i], rings[i + 1]
            for k in range(segs):
                kn = (k + 1) % segs
                bm_tmp.faces.new((rA[k], rA[kn], rB[kn], rB[k]))
        if cap:
            bm_tmp.faces.new(list(reversed(rings[0])))
            bm_tmp.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm_tmp, faces=bm_tmp.faces)
        self._merge_tmp(bm_tmp, mat, smooth)

    def add_sculpted_sheet(
        self,
        grid: list[list[V]],
        thickness: float,
        normal_dir: V,
        mat: str,
        smooth: bool = True,
        local: bool = True,
    ) -> None:
        """Extrude an M x N sculpted surface grid cleanly into a solid waterproof sheet."""
        rows = len(grid)
        cols = len(grid[0])
        if rows < 2 or cols < 2:
            return
        nd = normal_dir.normalized() * thickness
        bm_tmp = bmesh.new()
        top = [[bm_tmp.verts.new(V(p) if local else self._to_local(p)) for p in row] for row in grid]
        bot = [[bm_tmp.verts.new((V(p) if local else self._to_local(p)) - nd) for p in row] for row in grid]

        for r in range(rows - 1):
            for c in range(cols - 1):
                bm_tmp.faces.new((top[r][c], top[r][c + 1], top[r + 1][c + 1], top[r + 1][c]))
                bm_tmp.faces.new((bot[r][c], bot[r + 1][c], bot[r + 1][c + 1], bot[r][c + 1]))
        # Stitch perimeter edges
        for c in range(cols - 1):
            bm_tmp.faces.new((top[0][c], bot[0][c], bot[0][c + 1], top[0][c + 1]))
            bm_tmp.faces.new((top[-1][c + 1], bot[-1][c + 1], bot[-1][c], top[-1][c]))
        for r in range(rows - 1):
            bm_tmp.faces.new((top[r + 1][0], bot[r + 1][0], bot[r][0], top[r][0]))
            bm_tmp.faces.new((top[r][-1], bot[r][-1], bot[r + 1][-1], top[r + 1][-1]))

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
        smooth: bool = False,
        local: bool = True,
    ) -> None:
        """Extrude an arbitrary 2D polygon along Z in [z0, z1], then apply optional rot + offset."""
        if len(poly2d) < 3:
            return
        bm_tmp = bmesh.new()
        v_bot = [bm_tmp.verts.new((x, y, z0)) for x, y in poly2d]
        v_top = [bm_tmp.verts.new((x, y, z1)) for x, y in poly2d]
        bm_tmp.faces.new(list(reversed(v_bot)))
        bm_tmp.faces.new(v_top)
        n = len(poly2d)
        for i in range(n):
            j = (i + 1) % n
            bm_tmp.faces.new((v_bot[i], v_bot[j], v_top[j], v_top[i]))
        bmesh.ops.recalc_face_normals(bm_tmp, faces=bm_tmp.faces)
        pos = V(offset) if local else self._to_local(offset)
        xf = Matrix.Translation(pos) @ (rot if rot is not None else Matrix.Identity(4))
        bmesh.ops.transform(bm_tmp, matrix=xf, verts=bm_tmp.verts)
        self._merge_tmp(bm_tmp, mat, smooth)

    def add_rivet_line(
        self,
        p0: Iterable[float],
        p1: Iterable[float],
        count: int,
        radius: float,
        normal: Iterable[float],
        mat: str = "Riveted_Gunmetal",
        local: bool = True,
    ) -> None:
        a = V(p0) if local else self._to_local(p0)
        b = V(p1) if local else self._to_local(p1)
        nrm = V(normal).normalized()
        for i in range(count):
            t = 0.5 if count == 1 else i / (count - 1)
            c = a.lerp(b, t)
            self.add_cylinder(c - nrm * (radius * 0.25), c + nrm * (radius * 0.65), radius, radius * 0.72, segs=6, mat=mat, smooth=False, local=True)

    def add_cyborg_fang_emblem(
        self,
        center: Iterable[float],
        u_dir: Iterable[float],
        v_dir: Iterable[float],
        n_dir: Iterable[float],
        scale: float,
        thickness: float = 0.045,
        mat: str = "Black_Faction_Emblem",
        eye_mat: str = "sensor_red",
        local: bool = True,
    ) -> None:
        """Sculpt the sharp Cyborg Faction Fang emblem (matching the Temple of Science pediment!) on any oriented surface."""
        c = V(center) if local else self._to_local(center)
        u = V(u_dir).normalized()
        v = V(v_dir).normalized()
        n = V(n_dir).normalized()
        rot = Matrix((
            (u.x, v.x, n.x, 0.0),
            (u.y, v.y, n.y, 0.0),
            (u.z, v.z, n.z, 0.0),
            (0.0, 0.0, 0.0, 1.0),
        ))
        # Iconic menacing Cyborg winged-fang silhouette (pointed downward along -v, wings sweeping out ±u)
        fang_poly = [
            ( 0.00 * scale, -0.58 * scale),  # Sharp lower central fang tip
            ( 0.16 * scale, -0.08 * scale),  # Inner right jaw notch
            ( 0.56 * scale,  0.34 * scale),  # Outer right swept wingtip
            ( 0.28 * scale,  0.38 * scale),  # Upper right shoulder
            ( 0.12 * scale,  0.20 * scale),  # Upper right brow notch
            ( 0.00 * scale,  0.30 * scale),  # Central crown crest
            (-0.12 * scale,  0.20 * scale),  # Upper left brow notch
            (-0.28 * scale,  0.38 * scale),  # Upper left shoulder
            (-0.56 * scale,  0.34 * scale),  # Outer left swept wingtip
            (-0.16 * scale, -0.08 * scale),  # Inner left jaw notch
        ]
        self.add_prism(fang_poly, -0.01, thickness, mat, rot=rot, offset=c, smooth=False, local=True)

        # Twin narrow glowing crimson tactical eyes recessed inside the fang emblem!
        for sx in (-1.0, +1.0):
            eye_poly = [
                (sx * 0.05 * scale,  0.04 * scale),
                (sx * 0.22 * scale,  0.14 * scale),
                (sx * 0.17 * scale,  0.01 * scale),
            ]
            self.add_prism(eye_poly, thickness * 0.4, thickness + 0.014, eye_mat, rot=rot, offset=c, smooth=False, local=True)

    def _merge_tmp(self, bm_tmp: bmesh.types.BMesh, mat_name: str, smooth: bool) -> None:
        m_idx = self.mat_idx(mat_name)
        vmap: dict[bmesh.types.BMVert, bmesh.types.BMVert] = {}
        for v in bm_tmp.verts:
            vmap[v] = self.bm.verts.new(v.co)
        for f in bm_tmp.faces:
            try:
                nf = self.bm.faces.new([vmap[v] for v in f.verts])
                nf.material_index = m_idx
                nf.smooth = smooth
            except ValueError:
                pass
        bm_tmp.free()

    def build_mesh(self, mats: dict[str, bpy.types.Material]) -> bpy.types.Mesh:
        me = bpy.data.meshes.new(self.name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for mname in self.mat_names:
            me.materials.append(mats[mname])
        return me

    def build_object(
        self,
        mats: dict[str, bpy.types.Material],
        col: bpy.types.Collection,
        parent: bpy.types.Object | None = None,
        location: tuple[float, float, float] | None = None,
        rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ) -> bpy.types.Object:
        me = self.build_mesh(mats)
        obj = bpy.data.objects.new(self.name, me)
        obj.location = V(location) if location is not None else self.origin.copy()
        obj.rotation_euler = rotation
        col.objects.link(obj)
        if parent is not None:
            obj.parent = parent
        return obj
