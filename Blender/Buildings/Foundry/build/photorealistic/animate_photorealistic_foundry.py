"""Photorealistic Cyborg Foundry Animations & Depot-Standard Physical Death FX.

Clips baked at 24 fps onto per-object NLA tracks (Blender 4.5 action-slot safe):
- `Idle`     (0..96)  : Poised hydraulic breathing on articulated arms, simmering molten iron, subtle heat rings.
- `Research` (0..96)  : Staggered 2-joint electrode arm plunges into cauldron, electric-arc bursts, molten surge,
                        continuously rolling hot tank-armor slabs on the 7-roller conveyor.
- `Build`    (0..100) : Scrubbed modular erection from scale 0.001 at frame 0 to full 4.86m Foundry at frame 99.
- `Die`      (0..64)  : Catastrophic cauldron meltdown, arm recoil whips, snapping exhaust stacks, full sink < 0.01m.

`foundry_death_fx` collection (`Death`, 0..64) strictly follows the Depot Death Standard:
- Exact contract node `Flash_Foundry` (14-point radial blast star, ZERO icospheres).
- Physical solid debris & sharp kinetic particles only (`Blast_Spark_*`, `Molten_Drop_*`, `Debris_Plate_*`,
  `Debris_Concrete_*`, `Debris_Pipe_*`, `Rubble_Mound_*`, `Ember_*`).
- ZERO opaque/mesh smoke billows, dust clouds, solid fire blobs, or icospheres!
"""

from __future__ import annotations

import math
import random
import bpy
import bmesh
from mathutils import Euler, Matrix, Quaternion, Vector as V

from foundry_core_and_blockhouse import B0, CX, CY, BKX, BKY

FPS = 24
EPS_SCALE = V((0.001, 0.001, 0.001))


def _smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _ease_out_back(t: float, overshoot: float = 1.35) -> float:
    t = max(0.0, min(1.0, t))
    u = t - 1.0
    return 1.0 + (overshoot + 1.0) * (u ** 3) + overshoot * (u ** 2)


def _push_nla(obj: bpy.types.Object, clip_name: str, start: int) -> None:
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    act = ad.action
    act.name = f"{obj.name}_{clip_name}"
    tr = ad.nla_tracks.new()
    tr.name = clip_name
    st = tr.strips.new(clip_name, start, act)
    st.action_frame_start = act.frame_range[0]
    st.action_frame_end = act.frame_range[1]
    st.extrapolation = "NOTHING"
    ad.action = None


def _bake_object_clip(
    obj: bpy.types.Object,
    clip_name: str,
    frames: list[int],
    eval_fn,
) -> None:
    """Evaluate `eval_fn(f)` -> (loc, euler_or_quat, scale) and bake via Blender 4.5 keyframe_insert."""
    if not obj.animation_data:
        obj.animation_data_create()
    obj.animation_data.action = None
    use_quat = obj.rotation_mode == "QUATERNION"

    for f in frames:
        loc, rot, scl = eval_fn(f)
        obj.location = loc
        if use_quat:
            q = rot if isinstance(rot, Quaternion) else rot.to_quaternion()
            obj.rotation_quaternion = q
            obj.keyframe_insert(data_path="rotation_quaternion", frame=f)
        else:
            e = rot if isinstance(rot, Euler) else rot.to_euler(obj.rotation_mode)
            obj.rotation_euler = e
            obj.keyframe_insert(data_path="rotation_euler", frame=f)
        obj.scale = scl
        obj.keyframe_insert(data_path="location", frame=f)
        obj.keyframe_insert(data_path="scale", frame=f)

    # Set linear interpolation for clean sampled trajectories
    act = obj.animation_data.action
    if act:
        # Blender 4.5 layered action / legacy fcurve safe check
        fcurves = getattr(act, "fcurves", None)
        if fcurves:
            for fc in fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
    _push_nla(obj, clip_name, frames[0])


def _snapshot_rest(objs: dict[str, bpy.types.Object]) -> dict[str, tuple[V, Quaternion, V]]:
    rest: dict[str, tuple[V, Quaternion, V]] = {}
    for name, ob in objs.items():
        ob.rotation_mode = "QUATERNION"
        rest[name] = (
            ob.location.copy(),
            ob.rotation_quaternion.copy(),
            ob.scale.copy(),
        )
    return rest


def _q_euler(rx: float = 0.0, ry: float = 0.0, rz: float = 0.0) -> Quaternion:
    return Euler((rx, ry, rz), "XYZ").to_quaternion()


# ==============================================================================
# 1. IDLE CLIP (0..96, 4s loop)
# ==============================================================================
def _bake_idle(objs: dict[str, bpy.types.Object], rest: dict[str, tuple[V, Quaternion, V]], stack_tops: list[V]) -> None:
    frames = list(range(0, 97, 4))

    for name, ob in objs.items():
        loc0, q0, scl0 = rest[name]

        if name.startswith("arm_") and name.endswith("_upper"):
            idx = int(name.split("_")[1])
            ph = (idx - 1) * 2.1
            def fn(f, l0=loc0, r0=q0, s0=scl0, p=ph):
                ang = 2.0 * math.pi * f / 96.0
                pitch = math.radians(2.8) * math.sin(ang + p)
                return l0, r0 @ _q_euler(0.0, pitch, 0.0), s0
            _bake_object_clip(ob, "Idle", frames, fn)

        elif name.startswith("arm_") and name.endswith("_fore"):
            idx = int(name.split("_")[1])
            ph = (idx - 1) * 2.1 + 0.65
            def fn(f, l0=loc0, r0=q0, s0=scl0, p=ph):
                ang = 2.0 * math.pi * f / 96.0
                pitch = math.radians(-3.6) * math.sin(ang + p)
                return l0, r0 @ _q_euler(0.0, pitch, 0.0), s0
            _bake_object_clip(ob, "Idle", frames, fn)

        elif name == "crucible_melt":
            def fn(f, l0=loc0, r0=q0, s0=scl0):
                ang = 2.0 * math.pi * f / 96.0
                dz = 0.022 * math.sin(ang * 2.0)
                rz = math.radians(10.0) * math.sin(ang)
                sc_xy = 1.0 + 0.012 * math.sin(ang * 3.0)
                return l0 + V((0.0, 0.0, dz)), r0 @ _q_euler(0.0, 0.0, rz), V((sc_xy, sc_xy, 1.0))
            _bake_object_clip(ob, "Idle", frames, fn)

        elif name.startswith("arc_sparks_"):
            def fn(f, l0=loc0, r0=q0):
                return l0, r0, EPS_SCALE
            _bake_object_clip(ob, "Idle", [0, 96], fn)

        elif name.startswith("smoke_"):
            idx = int(name.split("_")[1])
            if idx <= 3:
                ph = (idx - 1) / 3.0
                st_p = stack_tops[(idx - 1) % 2]
                def fn(f, p=ph, base=st_p, r0=q0, i=idx):
                    u = (f / 96.0 + p) % 1.0
                    z = base.z + u * 1.15
                    dx = 0.14 * u + 0.04 * math.sin(u * 6.28 + i)
                    dy = 0.08 * u
                    fade = math.sin(u * math.pi)
                    sc = max(0.001, (0.38 + 0.52 * u) * fade)
                    return V((base.x + dx, base.y + dy, z)), r0 @ _q_euler(0.0, 0.0, u * 1.6), V((sc, sc, sc * 0.55))
                _bake_object_clip(ob, "Idle", list(range(0, 97, 3)), fn)
            else:
                def fn(f, l0=loc0, r0=q0):
                    return l0, r0, EPS_SCALE
                _bake_object_clip(ob, "Idle", [0, 96], fn)

        else:
            def fn(f, l0=loc0, r0=q0, s0=scl0):
                return l0, r0, s0
            _bake_object_clip(ob, "Idle", [0, 96], fn)


# ==============================================================================
# 2. RESEARCH CLIP (0..96, 4s loop — staggered 2-joint electrode plunges & hot slab rolling)
# ==============================================================================
def _arm_plunge_profile(u: float) -> tuple[float, float, float]:
    """Return (upper_pitch_rad, fore_pitch_rad, spark_intensity) for normalized cycle u in [0, 1)."""
    # Wind-up [0.00..0.24] -> forceful plunge [0.24..0.44] -> arc hold/weld [0.44..0.64] -> retract [0.64..1.00]
    if u < 0.24:
        k = _smoothstep(u / 0.24)
        return math.radians(-11.0 * k), math.radians(14.0 * k), 0.0
    if u < 0.44:
        k = _smoothstep((u - 0.24) / 0.20)
        up = math.radians(-11.0 + 37.0 * k)     # plunges to +26 deg
        fo = math.radians(14.0 - 30.0 * k)      # dips steeply to -16 deg
        spark = max(0.0, (k - 0.65) / 0.35)
        return up, fo, spark
    if u < 0.64:
        vibe = math.sin((u - 0.44) * 90.0)
        up = math.radians(26.0 + 1.4 * vibe)
        fo = math.radians(-16.0 - 2.0 * vibe)
        spark = 0.72 + 0.28 * abs(vibe)
        return up, fo, spark
    k = _smoothstep((u - 0.64) / 0.36)
    return math.radians(26.0 * (1.0 - k)), math.radians(-16.0 * (1.0 - k)), 0.0


def _bake_research(objs: dict[str, bpy.types.Object], rest: dict[str, tuple[V, Quaternion, V]], stack_tops: list[V]) -> None:
    frames = list(range(0, 97, 2))
    arm_phases = {1: 0.00, 2: 0.33, 3: 0.66}

    for name, ob in objs.items():
        loc0, q0, scl0 = rest[name]

        if name.startswith("arm_") and name.endswith("_upper"):
            idx = int(name.split("_")[1])
            ph = arm_phases[idx]
            def fn(f, l0=loc0, r0=q0, s0=scl0, p=ph):
                u = ((f / 96.0) * 2.0 + p) % 1.0
                up, _, _ = _arm_plunge_profile(u)
                return l0, r0 @ _q_euler(0.0, up, 0.0), s0
            _bake_object_clip(ob, "Research", frames, fn)

        elif name.startswith("arm_") and name.endswith("_fore"):
            idx = int(name.split("_")[1])
            ph = arm_phases[idx]
            def fn(f, l0=loc0, r0=q0, s0=scl0, p=ph):
                u = ((f / 96.0) * 2.0 + p) % 1.0
                _, fo, _ = _arm_plunge_profile(u)
                return l0, r0 @ _q_euler(0.0, fo, 0.0), s0
            _bake_object_clip(ob, "Research", frames, fn)

        elif name.startswith("arc_sparks_"):
            idx = int(name.split("_")[2])
            ph = arm_phases[idx]
            def fn(f, l0=loc0, r0=q0, p=ph, i=idx):
                u = ((f / 96.0) * 2.0 + p) % 1.0
                _, _, sp = _arm_plunge_profile(u)
                if sp <= 0.02:
                    return l0, r0, EPS_SCALE
                sc = 0.55 + 0.72 * sp
                rz = (f * 0.85 + i * 1.7) % (2.0 * math.pi)
                return l0 + V((0.0, 0.0, 0.04 * math.sin(f * 1.4))), r0 @ _q_euler(0.0, 0.0, rz), V((sc, sc, sc * 1.15))
            _bake_object_clip(ob, "Research", frames, fn)

        elif name == "crucible_melt":
            def fn(f, l0=loc0, r0=q0):
                # Surges whenever any arm is plunging!
                surge = 0.0
                for p in arm_phases.values():
                    u = ((f / 96.0) * 2.0 + p) % 1.0
                    _, _, sp = _arm_plunge_profile(u)
                    surge = max(surge, sp)
                ang = 2.0 * math.pi * f / 96.0
                dz = 0.025 * math.sin(ang * 4.0) + 0.085 * surge
                rz = ang * 0.5
                sxy = 1.0 + 0.028 * surge
                return l0 + V((0.0, 0.0, dz)), r0 @ _q_euler(0.0, 0.0, rz), V((sxy, sxy, 1.0 + 0.14 * surge))
            _bake_object_clip(ob, "Research", frames, fn)

        elif name in ("slab_1", "slab_2"):
            ph = 0.0 if name == "slab_1" else 0.5
            CHUTE_Y = CY - 1.38
            y_start = CHUTE_Y - 0.12
            y_end = CHUTE_Y - 1.14
            def fn(f, l0=loc0, r0=q0, p=ph, ys=y_start, ye=y_end):
                u = (f / 96.0 + p) % 1.0
                y = ys + (ye - ys) * u
                # Smooth emerge from furnace mouth & drop off conveyor end
                if u < 0.10:
                    sc = max(0.001, _smoothstep(u / 0.10))
                    dz = 0.0
                elif u > 0.88:
                    k = _smoothstep((u - 0.88) / 0.12)
                    sc = max(0.001, 1.0 - k)
                    dz = -0.14 * k
                else:
                    sc = 1.0
                    dz = 0.0
                return V((l0.x, y, l0.z + dz)), r0, V((sc, sc, sc))
            _bake_object_clip(ob, "Research", frames, fn)

        elif name.startswith("smoke_"):
            idx = int(name.split("_")[1])
            ph = (idx - 1) / 9.0
            st_p = stack_tops[(idx - 1) % 2]
            def fn(f, p=ph, base=st_p, r0=q0, i=idx):
                u = ((f / 96.0) * 2.0 + p) % 1.0
                z = base.z + u * 1.65
                dx = 0.22 * u + 0.05 * math.sin(u * 9.0 + i)
                dy = 0.12 * u
                fade = math.sin(u * math.pi)
                sc = max(0.001, (0.42 + 0.70 * u) * fade)
                return V((base.x + dx, base.y + dy, z)), r0 @ _q_euler(0.0, 0.0, u * 2.4 + i), V((sc, sc, sc * 0.58))
            _bake_object_clip(ob, "Research", frames, fn)

        elif name in ("blockhouse", "conveyor_chute"):
            def fn(f, l0=loc0, r0=q0, s0=scl0):
                # Subtle industrial forge machinery vibration
                vibe = 0.006 * math.sin(2.0 * math.pi * f / 12.0)
                return l0 + V((0.0, 0.0, vibe)), r0, s0
            _bake_object_clip(ob, "Research", frames, fn)

        else:
            def fn(f, l0=loc0, r0=q0, s0=scl0):
                return l0, r0, s0
            _bake_object_clip(ob, "Research", [0, 96], fn)


# ==============================================================================
# 3. BUILD CLIP (0..100 — scrubbed modular erection, Build(0) < 0.03m, Build(99) full 4.86m)
# ==============================================================================
def _bake_build(objs: dict[str, bpy.types.Object], rest: dict[str, tuple[V, Quaternion, V]]) -> None:
    frames = list(range(0, 101, 2))
    # (start_frame, end_frame, z_drop_offset, init_pitch_deg)
    schedule: dict[str, tuple[int, int, float, float]] = {
        "plinth":         (2,  18, -0.28,  0.0),
        "crucible_ring":  (14, 36, -0.75,  0.0),
        "blockhouse":     (22, 48, -0.95,  0.0),
        "hall_fang":      (44, 58,  0.12,  0.0),
        "conveyor_chute": (32, 54, -0.45,  0.0),
        "stack_1":        (46, 68, -1.10,  0.0),
        "stack_2":        (50, 72, -1.00,  0.0),
        "arm_1_base":     (42, 62, -0.60,  0.0),
        "arm_2_base":     (46, 66, -0.60,  0.0),
        "arm_3_base":     (50, 70, -0.60,  0.0),
        "arm_1_upper":    (58, 78,  0.00, -48.0),
        "arm_2_upper":    (62, 82,  0.00, -48.0),
        "arm_3_upper":    (66, 86,  0.00, -48.0),
        "arm_1_fore":     (70, 88,  0.00,  58.0),
        "arm_2_fore":     (74, 92,  0.00,  58.0),
        "arm_3_fore":     (78, 95,  0.00,  58.0),
        "crucible_melt":  (74, 94, -0.45,  0.0),
        "slab_1":         (82, 95,  0.00,  0.0),
        "slab_2":         (86, 97,  0.00,  0.0),
    }

    for name, ob in objs.items():
        loc0, q0, scl0 = rest[name]

        if name.startswith("arc_sparks_") or name.startswith("smoke_"):
            def fn(f, l0=loc0, r0=q0):
                return l0, r0, EPS_SCALE
            _bake_object_clip(ob, "Build", [0, 100], fn)
            continue

        f0, f1, dz0, pitch0 = schedule.get(name, (10, 50, -0.5, 0.0))

        def fn(f, l0=loc0, r0=q0, s0=scl0, s=f0, e=f1, dz=dz0, p0=pitch0):
            if f < s:
                return l0 + V((0.0, 0.0, dz)), r0 @ _q_euler(0.0, math.radians(p0), 0.0), EPS_SCALE
            if f >= e:
                return l0, r0, s0
            u = (f - s) / max(1.0, float(e - s))
            k = _smoothstep(u)
            sc_v = max(0.001, _ease_out_back(u, 0.35))
            loc = l0 + V((0.0, 0.0, dz * (1.0 - k)))
            rot = r0 @ _q_euler(0.0, math.radians(p0 * (1.0 - k)), 0.0)
            scl = V((s0.x * min(1.0, sc_v), s0.y * min(1.0, sc_v), s0.z * sc_v))
            return loc, rot, scl

        _bake_object_clip(ob, "Build", frames, fn)


# ==============================================================================
# 4. DIE CLIP (0..64 — catastrophic physical cauldron meltdown, full sink < 0.01m)
# ==============================================================================
def _sink_curve(f: int, f_start: int = 44, f_end: int = 62) -> float:
    if f <= f_start:
        return 0.0
    if f >= f_end:
        return 1.0
    return _smoothstep((f - f_start) / float(f_end - f_start))


def _bake_die(objs: dict[str, bpy.types.Object], rest: dict[str, tuple[V, Quaternion, V]]) -> None:
    frames = list(range(0, 65, 2))

    for name, ob in objs.items():
        loc0, q0, scl0 = rest[name]

        if name.startswith("smoke_"):
            def fn(f, l0=loc0, r0=q0):
                return V((l0.x, l0.y, -0.5)), r0, EPS_SCALE
            _bake_object_clip(ob, "Die", [0, 64], fn)

        elif name.startswith("arc_sparks_"):
            idx = int(name.split("_")[2])
            def fn(f, l0=loc0, r0=q0, i=idx):
                # Violent electrical short-circuit burst on frames 2..8, then sinks cleanly underground!
                if 2 <= f <= 8:
                    k = math.sin(((f - 2) / 6.0) * math.pi)
                    sc = max(0.001, 1.35 * k)
                    return l0 + V((0.0, 0.0, 0.15 * k)), r0 @ _q_euler(0.0, 0.0, f * 1.3 + i), V((sc, sc, sc * 1.4))
                return V((l0.x, l0.y, -0.5)), r0, EPS_SCALE
            _bake_object_clip(ob, "Die", frames, fn)

        elif name == "crucible_melt":
            def fn(f, l0=loc0, r0=q0, s0=scl0):
                # Brief breach swell inside the rim on frames 2..6, then drains down rapidly inside the tilting cauldron!
                if f <= 6:
                    k = _smoothstep(f / 6.0)
                    return l0 + V((0.0, 0.0, 0.12 * k)), r0, V((1.0, 1.0, 1.0 + 0.18 * k))
                k = _smoothstep((f - 6) / 22.0)
                sk = _sink_curve(f, 34, 56)
                sxy = max(0.001, (1.0 - 0.18 * k) * (1.0 - 0.99 * sk))
                sz = max(0.001, (1.0 - 0.35 * k) * (1.0 - 0.99 * sk))
                rot = r0 @ _q_euler(math.radians(14.0 * k), math.radians(-16.0 * k), 0.0)
                return l0 + V((0.12 * k, -0.10 * k, 0.12 - 0.92 * k - 1.50 * sk)), rot, V((sxy, sxy, sz))
            _bake_object_clip(ob, "Die", frames, fn)

        elif name == "crucible_ring":
            def fn(f, l0=loc0, r0=q0, s0=scl0):
                if f < 4:
                    return l0, r0, s0
                k = _smoothstep((f - 4) / 28.0)
                sk = _sink_curve(f, 42, 62)
                heave = 0.24 * math.sin(min(1.0, (f - 4) / 14.0) * math.pi)
                loc = l0 + V((0.18 * k, -0.14 * k, heave - 0.58 * k - 2.35 * sk))
                rot = r0 @ _q_euler(math.radians(16.0 * k), math.radians(-19.0 * k), math.radians(12.0 * k))
                sc = max(0.001, 1.0 - 0.95 * sk) if sk > 0.6 else 1.0
                return loc, rot, V((sc, sc, sc))
            _bake_object_clip(ob, "Die", frames, fn)

        elif name.startswith("arm_") and name.endswith("_base"):
            idx = int(name.split("_")[1])
            f_delay = 4 + (idx - 1) * 3
            def fn(f, l0=loc0, r0=q0, s0=scl0, fd=f_delay, i=idx):
                if f < fd:
                    return l0, r0, s0
                k = _smoothstep((f - fd) / 26.0)
                sk = _sink_curve(f, 44, 62)
                # Local -X is outward away from cauldron!
                out_dir = r0 @ V((-1.0, 0.0, 0.0))
                loc = l0 + out_dir * (0.48 * k) + V((0.0, 0.0, -0.42 * k - 2.85 * sk))
                rot = r0 @ _q_euler(math.radians(8.0 * (i - 2) * k), math.radians(-38.0 * k), math.radians(10.0 * k))
                sc = max(0.001, 1.0 - 0.96 * sk) if sk > 0.55 else 1.0
                return loc, rot, V((sc, sc, sc))
            _bake_object_clip(ob, "Die", frames, fn)

        elif name.startswith("arm_") and name.endswith("_upper"):
            idx = int(name.split("_")[1])
            f_delay = 3 + (idx - 1) * 3
            def fn(f, l0=loc0, r0=q0, s0=scl0, fd=f_delay):
                if f < fd:
                    return l0, r0, s0
                u = min(1.0, (f - fd) / 24.0)
                # Violent upward hydraulic whip then limp slump outward!
                if u < 0.35:
                    pitch = math.radians(-52.0 * _smoothstep(u / 0.35))
                else:
                    pitch = math.radians(-52.0 + 18.0 * _smoothstep((u - 0.35) / 0.65))
                return l0, r0 @ _q_euler(0.0, pitch, 0.0), s0
            _bake_object_clip(ob, "Die", frames, fn)

        elif name.startswith("arm_") and name.endswith("_fore"):
            idx = int(name.split("_")[1])
            f_delay = 3 + (idx - 1) * 3
            def fn(f, l0=loc0, r0=q0, s0=scl0, fd=f_delay):
                if f < fd:
                    return l0, r0, s0
                k = _smoothstep((f - fd) / 22.0)
                return l0, r0 @ _q_euler(0.0, math.radians(68.0 * k), 0.0), s0
            _bake_object_clip(ob, "Die", frames, fn)

        elif name in ("stack_1", "stack_2"):
            is_1 = (name == "stack_1")
            fd = 6 if is_1 else 10
            # Snap off blockhouse and topple outward in opposite directions with bounce!
            dir_v = V((-1.45, 0.72, 0.0)) if is_1 else V((0.88, 1.32, 0.0))
            rot_end = (math.radians(-78.0), math.radians(-62.0), math.radians(24.0)) if is_1 else (math.radians(-68.0), math.radians(52.0), math.radians(-20.0))
            def fn(f, l0=loc0, r0=q0, s0=scl0, d=fd, dv=dir_v, re=rot_end):
                if f < d:
                    return l0, r0, s0
                t = (f - d) / 24.0
                k = _smoothstep(t)
                # Gravity fall from roof Z≈2.48 down to ground Z≈0.22 + small bounce!
                if t < 0.80:
                    z_off = -2.18 * ((t / 0.80) ** 2)
                elif t < 1.05:
                    b = math.sin(((t - 0.80) / 0.25) * math.pi)
                    z_off = -2.18 + 0.22 * b
                else:
                    z_off = -2.18
                sk = _sink_curve(f, 44, 62)
                loc = l0 + dv * k + V((0.0, 0.0, z_off - 2.40 * sk))
                rot = r0 @ _q_euler(re[0] * k, re[1] * k, re[2] * k)
                sc = max(0.001, 1.0 - 0.96 * sk) if sk > 0.55 else 1.0
                return loc, rot, V((sc, sc, sc))
            _bake_object_clip(ob, "Die", frames, fn)

        elif name == "blockhouse":
            def fn(f, l0=loc0, r0=q0, s0=scl0):
                if f < 8:
                    return l0, r0, s0
                k = _smoothstep((f - 8) / 30.0)
                sk = _sink_curve(f, 44, 62)
                loc = l0 + V((-0.34 * k, 0.26 * k, -0.82 * k - 3.60 * sk))
                rot = r0 @ _q_euler(math.radians(-16.0 * k), math.radians(-14.0 * k), math.radians(7.0 * k))
                sc = max(0.001, 1.0 - 0.96 * sk) if sk > 0.55 else 1.0
                return loc, rot, V((sc, sc, sc))
            _bake_object_clip(ob, "Die", frames, fn)

        elif name == "hall_fang":
            def fn(f, l0=loc0, r0=q0, s0=scl0):
                # Parented to blockhouse; shears slightly loose during collapse
                if f < 14:
                    return l0, r0, s0
                k = _smoothstep((f - 14) / 20.0)
                return l0 + V((0.12 * k, -0.18 * k, 0.08 * math.sin(k * math.pi))), r0 @ _q_euler(0.0, 0.0, math.radians(18.0 * k)), s0
            _bake_object_clip(ob, "Die", frames, fn)

        elif name == "conveyor_chute":
            def fn(f, l0=loc0, r0=q0, s0=scl0):
                if f < 5:
                    return l0, r0, s0
                k = _smoothstep((f - 5) / 24.0)
                sk = _sink_curve(f, 44, 62)
                loc = l0 + V((0.12 * k, -0.64 * k, -0.36 * k - 2.10 * sk))
                rot = r0 @ _q_euler(math.radians(24.0 * k), math.radians(8.0 * k), math.radians(-14.0 * k))
                sc = max(0.001, 1.0 - 0.96 * sk) if sk > 0.55 else 1.0
                return loc, rot, V((sc, sc, sc))
            _bake_object_clip(ob, "Die", frames, fn)

        elif name in ("slab_1", "slab_2"):
            s_idx = 1 if name == "slab_1" else 2
            def fn(f, l0=loc0, r0=q0, s0=scl0, i=s_idx):
                if f < 4:
                    return l0, r0, s0
                t = min(1.0, (f - 4) / 22.0)
                arc_z = 0.85 * math.sin(t * math.pi) - 0.32 * t
                dx = (-0.55 if i == 1 else 0.78) * t
                dy = (-1.15 if i == 1 else -0.82) * t
                sk = _sink_curve(f, 46, 62)
                loc = l0 + V((dx, dy, arc_z - 1.40 * sk))
                rot = r0 @ _q_euler(math.radians(150.0 * t), math.radians(85.0 * i * t), math.radians(60.0 * t))
                sc = max(0.001, 1.0 - 0.96 * sk) if sk > 0.55 else 1.0
                return loc, rot, V((sc, sc, sc))
            _bake_object_clip(ob, "Die", frames, fn)

        elif name == "plinth":
            def fn(f, l0=loc0, r0=q0, s0=scl0):
                sk = _sink_curve(f, 46, 63)
                loc = l0 + V((0.0, 0.0, -0.95 * sk))
                sc = max(0.001, 1.0 - 0.96 * sk) if sk > 0.65 else 1.0
                return loc, r0, V((sc, sc, sc))
            _bake_object_clip(ob, "Die", frames, fn)

        else:
            def fn(f, l0=loc0, r0=q0, s0=scl0):
                sk = _sink_curve(f, 44, 62)
                sc = max(0.001, 1.0 - 0.98 * sk)
                return l0 + V((0.0, 0.0, -2.0 * sk)), r0, V((sc, sc, sc))
            _bake_object_clip(ob, "Die", frames, fn)


# ==============================================================================
# 5. DEPOT-STANDARD PHYSICAL DEATH FX (`foundry_death_fx`, track `Death`, 0..64)
#    ZERO smoke billows, ZERO dust clouds, ZERO fire blobs, ZERO icospheres!
# ==============================================================================
def _make_mesh_obj(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material, col: bpy.types.Collection, loc=(0, 0, 0)) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    ob.location = V(loc)
    ob.rotation_mode = "QUATERNION"
    col.objects.link(ob)
    return ob


def _create_radial_star_mesh(name: str, rays: int, r_in: float, r_out: float, mat: bpy.types.Material, col: bpy.types.Collection, loc: tuple[float, float, float]) -> bpy.types.Object:
    """Create a crisp 3D 14-point faceted radial blast star (ZERO icospheres!)."""
    bm = bmesh.new()
    rng = random.Random(4201)
    for k in range(rays):
        phi = math.acos(1.0 - 2.0 * (k + 0.5) / rays)
        theta = math.pi * (1.0 + 5.0 ** 0.5) * k
        d = V((math.sin(phi) * math.cos(theta), math.sin(phi) * math.sin(theta), math.cos(phi))).normalized()
        up = V((0.0, 0.0, 1.0)) if abs(d.z) < 0.9 else V((1.0, 0.0, 0.0))
        u = d.cross(up).normalized()
        v = d.cross(u).normalized()
        l_ray = r_out * rng.uniform(0.75, 1.25)
        w = r_in * rng.uniform(0.32, 0.48)
        base_verts = [
            bm.verts.new(u * w),
            bm.verts.new(v * w),
            bm.verts.new(-u * w),
            bm.verts.new(-v * w),
        ]
        tip = bm.verts.new(d * l_ray)
        tail = bm.verts.new(-d * (r_in * 0.45))
        for i in range(4):
            a, b = base_verts[i], base_verts[(i + 1) % 4]
            bm.faces.new((a, b, tip))
            bm.faces.new((b, a, tail))
    return _make_mesh_obj(name, bm, mat, col, loc=loc)


def _create_diamond_streak(name: str, length: float, width: float, mat: bpy.types.Material, col: bpy.types.Collection) -> bpy.types.Object:
    """Velocity-aligned sharp 8-face elongated spark/ember diamond oriented along +Y."""
    bm = bmesh.new()
    v_tip = bm.verts.new(V((0.0, length * 0.65, 0.0)))
    v_tail = bm.verts.new(V((0.0, -length * 0.35, 0.0)))
    ring = [
        bm.verts.new(V((width, 0.0, 0.0))),
        bm.verts.new(V((0.0, 0.0, width))),
        bm.verts.new(V((-width, 0.0, 0.0))),
        bm.verts.new(V((0.0, 0.0, -width))),
    ]
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        bm.faces.new((a, b, v_tip))
        bm.faces.new((b, a, v_tail))
    return _make_mesh_obj(name, bm, mat, col)


def _create_chunk(name: str, sx: float, sy: float, sz: float, seed: int, mat: bpy.types.Material, col: bpy.types.Collection) -> bpy.types.Object:
    """Craggy faceted angular plate or concrete/slag debris chunk (no spheres!)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx * rng.uniform(0.74, 1.28)
        v.co.y *= sy * rng.uniform(0.74, 1.28)
        v.co.z *= sz * rng.uniform(0.72, 1.25)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(sx, sy, sz) * 0.14, segments=1, affect="EDGES", clamp_overlap=True)
    return _make_mesh_obj(name, bm, mat, col)


def _create_pipe_shard(name: str, length: float, radius: float, mat: bpy.types.Material, col: bpy.types.Collection) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=radius, radius2=radius * 0.88, depth=length)
    return _make_mesh_obj(name, bm, mat, col)


def _create_rubble_mound(name: str, r: float, h: float, seed: int, mat: bpy.types.Material, col: bpy.types.Collection) -> bpy.types.Object:
    """Low craggy angular mound built from irregular faceted prism wedges (ZERO spheres!)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(5):
        ox, oy = rng.uniform(-r * 0.45, r * 0.45), rng.uniform(-r * 0.45, r * 0.45)
        sx = r * rng.uniform(0.45, 0.85)
        sy = r * rng.uniform(0.45, 0.85)
        sz = h * rng.uniform(0.55, 1.15)
        res = bmesh.ops.create_cube(bm, size=1.0)
        rot_m = Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Rotation(rng.uniform(-0.35, 0.35), 4, "X")
        for v in res["verts"]:
            p = V((v.co.x * sx, v.co.y * sy, (v.co.z + 0.5) * sz))
            v.co = (rot_m @ p) + V((ox, oy, 0.0))
    return _make_mesh_obj(name, bm, mat, col)


def _ballistic_pos_vel(p0: V, v0: V, t: float, g: float = 9.8, ground_z: float = 0.08, bounce: float = 0.32) -> tuple[V, V]:
    """Analytic parabolic trajectory with single realistic bounce & slide friction."""
    if t <= 0.0:
        return p0.copy(), v0.copy()
    # Solve z(t) = p0.z + v0.z * t - 0.5 * g * t^2 = ground_z
    a = 0.5 * g
    b = -v0.z
    c = ground_z - p0.z
    disc = b * b - 4.0 * a * c
    t_hit = (-b + math.sqrt(max(0.0, disc))) / (2.0 * a) if disc >= 0.0 else 99.0
    if t <= t_hit:
        pos = V((p0.x + v0.x * t, p0.y + v0.y * t, p0.z + v0.z * t - 0.5 * g * t * t))
        vel = V((v0.x, v0.y, v0.z - g * t))
        return pos, vel
    # After first bounce
    dt = t - t_hit
    vz_impact = abs(v0.z - g * t_hit)
    vz1 = vz_impact * bounce
    vx1, vy1 = v0.x * 0.45, v0.y * 0.45
    t_b2 = (2.0 * vz1) / g if vz1 > 0.15 else 0.0
    p_hit = V((p0.x + v0.x * t_hit, p0.y + v0.y * t_hit, ground_z))
    if dt <= t_b2 and t_b2 > 0.0:
        pos = V((p_hit.x + vx1 * dt, p_hit.y + vy1 * dt, ground_z + vz1 * dt - 0.5 * g * dt * dt))
        vel = V((vx1, vy1, vz1 - g * dt))
        return pos, vel
    # Settled with short friction skid
    t_settle = min(0.35, max(0.0, dt - t_b2))
    pos = V((p_hit.x + vx1 * (t_b2 + t_settle * 0.4), p_hit.y + vy1 * (t_b2 + t_settle * 0.4), ground_z))
    return pos, V((0.0, 0.0, 0.0))


def _build_and_bake_death_fx(mats: dict[str, bpy.types.Material]) -> bpy.types.Collection:
    if "foundry_death_fx" in bpy.data.collections:
        old = bpy.data.collections["foundry_death_fx"]
        for ob in list(old.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(old)

    fx_col = bpy.data.collections.new("foundry_death_fx")
    bpy.context.scene.collection.children.link(fx_col)
    rng = random.Random(7331)
    frames = list(range(0, 65, 2))
    cauldron_origin = (CX, CY, B0 + 1.18)

    # 1. Contract `Flash_Foundry` — 14-point radial electric-molten blast star (ZERO icospheres!)
    flash = _create_radial_star_mesh(
        "Flash_Foundry", rays=14, r_in=0.22, r_out=1.55,
        mat=mats["Arc_Electric_Spark"], col=fx_col, loc=cauldron_origin,
    )
    def fn_flash(f):
        if f < 2 or f > 12:
            return V(cauldron_origin), Quaternion(), EPS_SCALE
        if f <= 5:
            k = _smoothstep((f - 2) / 3.0)
            sc = max(0.001, 0.35 + 0.95 * k)
        else:
            k = _smoothstep((f - 5) / 7.0)
            sc = max(0.001, 1.30 * (1.0 - k))
        return V(cauldron_origin), _q_euler(f * 0.25, f * 0.18, f * 0.42), V((sc, sc, sc))
    _bake_object_clip(flash, "Death", frames, fn_flash)

    # 2. `Blast_Spark_01..24` — sharp velocity-aligned electrical & slag spark streaks
    for i in range(1, 25):
        mat_sp = mats["Arc_Electric_Spark"] if i % 3 == 0 else mats["Furnace_Amber"]
        ob = _create_diamond_streak(f"Blast_Spark_{i:02d}", length=rng.uniform(0.32, 0.62), width=rng.uniform(0.018, 0.032), mat=mat_sp, col=fx_col)
        az = rng.uniform(0.0, 2.0 * math.pi)
        el = rng.uniform(0.18, 1.15)
        spd = rng.uniform(4.8, 9.6)
        v0 = V((math.cos(az) * math.cos(el) * spd, math.sin(az) * math.cos(el) * spd, math.sin(el) * spd))
        p0 = V(cauldron_origin) + V((math.cos(az) * 0.45, math.sin(az) * 0.45, rng.uniform(-0.15, 0.35)))
        f_start = rng.randint(2, 7)
        life = rng.randint(12, 24)
        def fn_sp(f, p=p0, v=v0, fs=f_start, lf=life):
            if f < fs or f > fs + lf:
                return p, Quaternion(), EPS_SCALE
            t = (f - fs) / float(FPS)
            pos, vel = _ballistic_pos_vel(p, v, t, g=11.0, ground_z=0.05, bounce=0.25)
            q = vel.to_track_quat("Y", "Z") if vel.length > 0.05 else Quaternion()
            u = (f - fs) / float(lf)
            sc = max(0.001, math.sin(u * math.pi) * 1.15)
            return pos, q, V((sc, sc * (0.7 + 0.08 * vel.length), sc))
        _bake_object_clip(ob, "Death", frames, fn_sp)

    # 3. `Molten_Drop_01..16` — jagged incandescent molten-iron splash droplets arcing out of cauldron!
    for i in range(1, 17):
        mat_m = mats["Molten_Iron_Bath"] if i % 2 == 0 else mats["Hot_Cast_Slab"]
        ob = _create_diamond_streak(f"Molten_Drop_{i:02d}", length=rng.uniform(0.16, 0.30), width=rng.uniform(0.042, 0.075), mat=mat_m, col=fx_col)
        az = (i - 1) * (2.0 * math.pi / 16.0) + rng.uniform(-0.18, 0.18)
        spd = rng.uniform(2.8, 6.2)
        vz = rng.uniform(4.2, 7.6)
        v0 = V((math.cos(az) * spd, math.sin(az) * spd, vz))
        p0 = V((CX + math.cos(az) * 0.55, CY + math.sin(az) * 0.55, B0 + 1.05))
        f_start = rng.randint(2, 6)
        def fn_md(f, p=p0, v=v0, fs=f_start):
            if f < fs:
                return p, Quaternion(), EPS_SCALE
            t = (f - fs) / float(FPS)
            pos, vel = _ballistic_pos_vel(p, v, t, g=11.5, ground_z=0.06, bounce=0.18)
            q = vel.to_track_quat("Y", "Z") if vel.length > 0.15 else _q_euler(0.0, 0.0, 0.0)
            sk = _sink_curve(f, 42, 58)
            sc = max(0.001, 1.0 - sk)
            return pos + V((0.0, 0.0, -0.35 * sk)), q, V((sc, sc, sc))
        _bake_object_clip(ob, "Death", frames, fn_md)

    # 4. `Debris_Plate_01..12` — torn riveted olive/crimson/gunmetal armor plates spinning outward
    plate_mats = [mats["Olive_Armor"], mats["Riveted_Gunmetal"], mats["team_color"], mats["Rust_Oxide_Iron"]]
    for i in range(1, 13):
        ob = _create_chunk(
            f"Debris_Plate_{i:02d}",
            sx=rng.uniform(0.28, 0.58), sy=rng.uniform(0.22, 0.44), sz=rng.uniform(0.035, 0.07),
            seed=900 + i, mat=plate_mats[i % len(plate_mats)], col=fx_col,
        )
        az = (i - 1) * (2.0 * math.pi / 12.0) + rng.uniform(-0.22, 0.22)
        spd = rng.uniform(2.2, 4.9)
        v0 = V((math.cos(az) * spd, math.sin(az) * spd, rng.uniform(3.2, 6.4)))
        p0 = V((CX + math.cos(az) * 0.95, CY + math.sin(az) * 0.95, B0 + rng.uniform(0.95, 2.05)))
        spin = V((rng.uniform(-9.0, 9.0), rng.uniform(-9.0, 9.0), rng.uniform(-7.0, 7.0)))
        f_start = rng.randint(3, 9)
        def fn_pl(f, p=p0, v=v0, sp=spin, fs=f_start):
            if f < fs:
                return p, Quaternion(), EPS_SCALE
            t = (f - fs) / float(FPS)
            pos, vel = _ballistic_pos_vel(p, v, t, g=10.5, ground_z=0.06, bounce=0.30)
            t_rot = min(t, 1.35)
            q = _q_euler(sp.x * t_rot, sp.y * t_rot, sp.z * t_rot)
            sk = _sink_curve(f, 46, 62)
            sc = max(0.001, 1.0 - 0.95 * sk) if sk > 0.45 else 1.0
            return pos + V((0.0, 0.0, -0.55 * sk)), q, V((sc, sc, sc))
        _bake_object_clip(ob, "Death", frames, fn_pl)

    # 5. `Debris_Concrete_01..10` — fractured angular concrete & soot masonry chunks
    for i in range(1, 11):
        mat_c = mats["Weathered_Concrete"] if i % 2 == 0 else mats["Concrete_Soot"]
        ob = _create_chunk(
            f"Debris_Concrete_{i:02d}",
            sx=rng.uniform(0.18, 0.36), sy=rng.uniform(0.16, 0.32), sz=rng.uniform(0.14, 0.26),
            seed=1200 + i, mat=mat_c, col=fx_col,
        )
        az = rng.uniform(0.0, 2.0 * math.pi)
        spd = rng.uniform(1.8, 4.4)
        v0 = V((math.cos(az) * spd, math.sin(az) * spd, rng.uniform(2.6, 5.4)))
        p0 = V((CX + math.cos(az) * 1.15, CY + math.sin(az) * 1.15, B0 + rng.uniform(0.35, 1.25)))
        spin = V((rng.uniform(-7.0, 7.0), rng.uniform(-7.0, 7.0), rng.uniform(-6.0, 6.0)))
        f_start = rng.randint(4, 10)
        def fn_co(f, p=p0, v=v0, sp=spin, fs=f_start):
            if f < fs:
                return p, Quaternion(), EPS_SCALE
            t = (f - fs) / float(FPS)
            pos, _ = _ballistic_pos_vel(p, v, t, g=11.0, ground_z=0.10, bounce=0.22)
            t_rot = min(t, 1.25)
            q = _q_euler(sp.x * t_rot, sp.y * t_rot, sp.z * t_rot)
            sk = _sink_curve(f, 46, 62)
            sc = max(0.001, 1.0 - 0.95 * sk) if sk > 0.45 else 1.0
            return pos + V((0.0, 0.0, -0.60 * sk)), q, V((sc, sc, sc))
        _bake_object_clip(ob, "Death", frames, fn_co)

    # 6. `Debris_Pipe_01..06` — torn copper conduits & ceramic insulator barrels
    for i in range(1, 7):
        mat_p = mats["Aged_Bronze_Conduit"] if i <= 4 else mats["Glazed_Ceramic"]
        ob = _create_pipe_shard(f"Debris_Pipe_{i:02d}", length=rng.uniform(0.45, 0.92), radius=rng.uniform(0.055, 0.095), mat=mat_p, col=fx_col)
        az = rng.uniform(0.0, 2.0 * math.pi)
        spd = rng.uniform(2.4, 4.8)
        v0 = V((math.cos(az) * spd, math.sin(az) * spd, rng.uniform(3.4, 6.2)))
        p0 = V((BKX * 0.4 + CX * 0.6 + math.cos(az) * 0.9, BKY * 0.4 + CY * 0.6 + math.sin(az) * 0.9, B0 + rng.uniform(1.2, 2.2)))
        spin = V((rng.uniform(-8.0, 8.0), rng.uniform(-8.0, 8.0), rng.uniform(-5.0, 5.0)))
        f_start = rng.randint(5, 11)
        def fn_pp(f, p=p0, v=v0, sp=spin, fs=f_start):
            if f < fs:
                return p, Quaternion(), EPS_SCALE
            t = (f - fs) / float(FPS)
            pos, _ = _ballistic_pos_vel(p, v, t, g=10.5, ground_z=0.08, bounce=0.28)
            t_rot = min(t, 1.35)
            q = _q_euler(sp.x * t_rot, sp.y * t_rot, sp.z * t_rot)
            sk = _sink_curve(f, 46, 62)
            sc = max(0.001, 1.0 - 0.95 * sk) if sk > 0.45 else 1.0
            return pos + V((0.0, 0.0, -0.55 * sk)), q, V((sc, sc, sc))
        _bake_object_clip(ob, "Death", frames, fn_pp)

    # 7. `Rubble_Mound_01..04` — low craggy slag & charred concrete rubble piles emerging on collapse
    rubble_spots = [
        (CX + 0.15, CY - 0.10, 0.95, 0.42),
        (BKX + 0.25, BKY - 0.15, 0.88, 0.48),
        (CX + 1.25, CY - 0.72, 0.68, 0.32),
        (CX - 0.92, CY - 1.05, 0.66, 0.30),
    ]
    for idx, (rx, ry, rr, rh) in enumerate(rubble_spots, start=1):
        mat_r = mats["Slag_Crust"] if idx % 2 else mats["Concrete_Soot"]
        ob = _create_rubble_mound(f"Rubble_Mound_{idx:02d}", rr, rh, seed=1600 + idx, mat=mat_r, col=fx_col)
        def fn_rb(f, x=rx, y=ry, i=idx):
            if f < 10:
                return V((x, y, 0.0)), Quaternion(), EPS_SCALE
            grow = _smoothstep((f - 10) / 14.0)
            sk = _sink_curve(f, 46, 62)
            sc = max(0.001, grow * (1.0 - sk))
            return V((x, y, -0.55 * sk)), _q_euler(0.0, 0.0, i * 0.7), V((sc, sc, sc))
        _bake_object_clip(ob, "Death", frames, fn_rb)

    # 8. `Ember_01..20` — sharp faceted rising embers drifting upward from the melted pit
    for i in range(1, 21):
        mat_e = mats["Furnace_Amber"] if i % 2 else mats["Hot_Cast_Slab"]
        ob = _create_diamond_streak(f"Ember_{i:02d}", length=rng.uniform(0.07, 0.13), width=rng.uniform(0.016, 0.028), mat=mat_e, col=fx_col)
        az = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(0.15, 1.75)
        x0, y0 = CX + math.cos(az) * rad, CY + math.sin(az) * rad
        z0 = B0 + rng.uniform(0.35, 1.35)
        f_start = rng.randint(6, 20)
        vz = rng.uniform(1.1, 2.4)
        swirl = rng.uniform(1.8, 3.8)
        def fn_em(f, x=x0, y=y0, z=z0, fs=f_start, v_z=vz, sw=swirl, a=az):
            if f < fs or f > 60:
                return V((x, y, z)), Quaternion(), EPS_SCALE
            t = (f - fs) / float(FPS)
            u = (f - fs) / max(1.0, float(60 - fs))
            px = x + 0.32 * math.sin(t * sw + a)
            py = y + 0.32 * math.cos(t * sw + a)
            pz = z + v_z * t
            sc = max(0.001, math.sin(u * math.pi))
            return V((px, py, pz)), _q_euler(t * 5.0, t * 4.0, t * 6.0), V((sc, sc, sc))
        _bake_object_clip(ob, "Death", frames, fn_em)

    return fx_col


# ==============================================================================
# 6. PREVIEW HELPER & MASTER ENTRYPOINT
# ==============================================================================
def preview_clip(clip_name: str, frame: int = 0) -> None:
    """Activate only the requested NLA clip on `foundry` (and `foundry_death_fx` when Die) at `frame`."""
    scene = bpy.context.scene
    vl_children = bpy.context.view_layer.layer_collection.children

    if "foundry_death_fx" in vl_children:
        vl_children["foundry_death_fx"].exclude = (clip_name != "Die")

    if "foundry" in bpy.data.collections:
        for ob in bpy.data.collections["foundry"].objects:
            if not ob.animation_data:
                continue
            ob.animation_data.action = None
            for tr in ob.animation_data.nla_tracks:
                tr.mute = (tr.name != clip_name)

    if "foundry_death_fx" in bpy.data.collections:
        for ob in bpy.data.collections["foundry_death_fx"].objects:
            if not ob.animation_data:
                continue
            ob.animation_data.action = None
            for tr in ob.animation_data.nla_tracks:
                tr.mute = (clip_name != "Die")

    scene.frame_start = 0
    scene.frame_end = 100 if clip_name == "Build" else (64 if clip_name == "Die" else 96)
    scene.frame_set(frame)
    bpy.context.view_layer.update()


def animate_foundry(
    objs: dict[str, bpy.types.Object],
    mats: dict[str, bpy.types.Material],
    stack_tops: list[V],
) -> bpy.types.Collection:
    scene = bpy.context.scene
    scene.render.fps = FPS
    rest = _snapshot_rest(objs)

    _bake_idle(objs, rest, stack_tops)
    _bake_research(objs, rest, stack_tops)
    _bake_build(objs, rest)
    _bake_die(objs, rest)
    fx_col = _build_and_bake_death_fx(mats)

    # Restore clean Idle(0) with foundry_death_fx excluded at rest!
    preview_clip("Idle", 0)
    return fx_col
