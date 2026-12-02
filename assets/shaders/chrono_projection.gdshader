shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled;

uniform vec4 tint : source_color = vec4(.22, .90, 1.0, 1.0);
uniform bool glass = false;
uniform float strength = .74;
instance uniform float spell_age = 0.0;
instance uniform float fade = 1.0;
varying float height;

void vertex() {
	height = VERTEX.y;
	if (glass) {
		float chamber = clamp(abs(height), 0.0, 1.0);
		float radius = .085 + .915 * smoothstep(.012, .88, chamber);
		radius *= 1.0 - .10 * smoothstep(.76, 1.0, chamber);
		VERTEX.xz *= radius;
	}
}

void fragment() {
	float rim = pow(1.0 - abs(dot(normalize(NORMAL), normalize(VIEW))), 1.5);
	float scan = .5 + .5 * sin(height * 33.0 - spell_age * 10.0);
	float appear = smoothstep(.12, .32, spell_age);
	float dissolve = 1.0 - smoothstep(.92, 1.62, spell_age);
	float luminance = glass ? .47 + .39 * rim + .14 * scan : .94;
	float coverage = glass ? .16 + .51 * rim + .08 * scan : strength;
	ALBEDO = tint.rgb * luminance * 1.8;
	ALPHA = coverage * fade * appear * dissolve;
}
