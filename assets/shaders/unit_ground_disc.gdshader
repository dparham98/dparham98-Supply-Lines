shader_type spatial;
// Ground disc (docs/TEAM_MARKERS.md): a soft dark patch on the ground under every unit, always shown, so a unit
// stands off whatever ground it is on. It is the same rounded shape as the team marker, with no colour of its own.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Half the disc's width and length in metres. Each unit scene sets it to match its PlaneMesh.
instance uniform vec2 half_size = vec2(0.85, 0.85);
// How dark the middle is, and how much of the radius the edge fades over.
uniform float darkness = 0.42;
uniform float fade = 0.55;
uniform vec3 shade : source_color = vec3(0.02, 0.03, 0.02);
varying vec2 local;
void vertex() {
 local = VERTEX.xz;
}
void fragment() {
 // Signed distance to a rectangle with fully rounded ends: negative inside.
 float radius = min(half_size.x, half_size.y);
 vec2 q = abs(local) - (half_size - vec2(radius));
 float d = length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0) - radius;
 ALBEDO = shade;
 ALPHA = (1.0 - smoothstep(-radius * fade, 0.0, d)) * darkness;
}
