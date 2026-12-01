shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform vec4 ice : source_color = vec4(0.35, 0.92, 1.0, 1.0);
uniform vec4 brass : source_color = vec4(1.0, 0.81, 0.40, 1.0);
uniform float spin = 1.0;
uniform float opacity = 0.85;

float stroke(float radius, float center, float width, float aa) {
    return 1.0 - smoothstep(width, width + aa, abs(radius - center));
}

void fragment() {
    vec2 uv = UV * 2.0 - 1.0;
    float radius = length(uv);
    float aa = clamp(fwidth(radius), 0.003, 0.045);
    float angle = atan(uv.y, uv.x) + TIME * spin * 1.8;
    float cut = smoothstep(-0.75, -0.45, cos(angle * 3.0));
    float track = stroke(radius, 0.88, 0.024, aa) * mix(0.11, 1.0, cut);
    float brass_arc = stroke(radius, 0.776, 0.016, aa) * smoothstep(0.52, 0.63, cos(angle * 2.0 + 1.1));
    float ticks = smoothstep(0.85, 0.95, cos(angle * 12.0)) * stroke(radius, 0.80, 0.040, aa);
    float gold = max(brass_arc, ticks * 0.80);
    float glow = exp(-36.0 * abs(radius - 0.88)) * cut * 0.13;
    ALBEDO = mix(ice.rgb * 1.45, brass.rgb * 1.28, gold / max(0.001, track + gold));
    ALPHA = opacity * clamp(track + gold + glow, 0.0, 1.0);
}
