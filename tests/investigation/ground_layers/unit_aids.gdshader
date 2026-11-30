shader_type spatial;
// Prototype: a soft dark disc on the ground under a unit, so it stands off any ground colour.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
instance uniform vec4 team_color : source_color = vec4(0.0);
instance uniform vec2 half_size = vec2(0.85, 0.85);
uniform float darkness = 0.42;
uniform float ring = 0.0;
uniform vec4 ring_color : source_color = vec4(1.0);
varying vec2 local;
void vertex() { local = VERTEX.xz; }
void fragment() {
 float radius = min(half_size.x, half_size.y);
 vec2 q = abs(local) - (half_size - vec2(radius));
 float d = length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0) - radius;
 float disc = 1.0 - smoothstep(-radius * 0.55, 0.0, d);
 float aa = max(fwidth(d), 0.0001);
 float rim = (1.0 - smoothstep(-aa, 0.0, d)) * smoothstep(-0.16 - aa, -0.16, d) * ring;
 ALBEDO = mix(vec3(0.02, 0.03, 0.02), ring_color.rgb, rim);
 ALPHA = max(disc * darkness, rim * 0.95);
}
