shader_type spatial;
// The Grail Sentinel's Slow (docs/MIST_AND_SLOW.md): a blue and gold sigil laid on the ground, drawn on a flat quad
// whose edge is the field's radius. An outer double ring of gold, a band of runes between, and an inner
// eight-pointed star of blue that turns slowly. The whole pulses gently. `draw_in` and `fade` (0..1, per instance, from
// spell_look.gd) draw it in from the rim and let it die away.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

uniform vec4 gold : source_color = vec4(1.0, 0.78, 0.32, 1.0);
uniform vec4 blue : source_color = vec4(0.35, 0.62, 1.0, 1.0);
uniform float strength = 0.95;
uniform float turn_speed = 0.35;
uniform float pulse_speed = 3.2;
// The shared Stimulus mark keeps its own full-duration appearance.
uniform float afterglow = 1.0;
uniform bool engraved_clock = false;
instance uniform float spell_age = 0.0;
instance uniform float fade = 1.0;
instance uniform float draw_in = 1.0;

float hash(float n) { return fract(sin(n * 91.345) * 47453.5453); }
float band(float x, float centre, float width) { return 1.0 - smoothstep(width * 0.5, width * 0.5 + 0.008, abs(x - centre)); }

float line_segment(vec2 p, vec2 a, vec2 b) {
	vec2 ba = b - a;
	return length(p - a - ba * clamp(dot(p-a, ba) / dot(ba,ba), 0.0, 1.0));
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x);
	float pulse = 0.75 + 0.25 * sin(TIME * pulse_speed);
	// Gold double ring at the edge.
	float rings = band(r, 0.95, 0.04) + band(r, 0.86, 0.02);
	// Runes: short strokes of varied length and lean in the band between the rings, turning against the star.
	float ra = a - TIME * turn_speed * 0.5;
	float seg = floor((ra / 6.28318 + 0.5) * 40.0);
	float u = fract((ra / 6.28318 + 0.5) * 40.0);
	float h = hash(seg);
	float stroke = (1.0 - smoothstep(0.07, 0.13, abs(u - 0.5 - (r - 0.9) * (h - 0.5) * 6.0)));
	float runes = stroke * band(r, 0.905, 0.04 + 0.03 * h) * step(0.2, h);
	// The inner star: eight points, blue, turning.
	float sa = a + TIME * turn_speed;
	float k = abs(fract(sa / 6.28318 * 8.0) - 0.5) * 2.0;
	float star_edge = mix(0.7, 0.28, k);
	float star = band(r, star_edge, 0.028) * step(0.2, r);
	float inner = band(r, 0.28, 0.028) + band(r, 0.7, 0.018);
	if (engraved_clock) {
		// The minute track carries alternating fork, flag and hour markings between two thin rails.
		rings = band(r, .965, .013) + band(r, .816, .010);
		float turns = (ra / TAU + .5) * 30.0;
		float glyph = mod(floor(turns), 3.0);
		vec2 c = vec2(fract(turns) - .5, (r - .891) / .102);
		float d = line_segment(c, vec2(-.12,-.38), vec2(-.12,.38));
		d = min(d, line_segment(c, vec2(-.12,.28), vec2(.19,.08)));
		if (glyph < 1.) {
			d = min(d, line_segment(c, vec2(.19,.08), vec2(-.12,-.1)));
		} else if (glyph < 2.) {
			d = min(d, line_segment(c, vec2(-.12,-.04), vec2(.15,-.26)));
		} else {
			d = min(d, line_segment(c, vec2(.19,-.34), vec2(.19,.34)));
		}
		runes = 1.0 - smoothstep(.035, .035 + max(.025, fwidth(d)), d);
		// Intersect each angular sector with a straight star edge, as on the shield's compass.
		float sector = mod(sa, TAU) / (PI / 8.0);
		float i = floor(sector);
		float f = fract(sector) * (PI / 8.0);
		float r0 = mod(i, 2.) == 0. ? (.70 - .13 * mod(i / 2., 2.)) : .285;
		float j = mod(i + 1., 16.);
		float r1 = mod(j, 2.) == 0. ? (.70 - .13 * mod(j / 2., 2.)) : .285;
		float edge_radius = r0*r1*sin(PI/8.) / (r1*sin(PI/8.-f) + r0*sin(f));
		star = band(r, edge_radius, .025) + (1.0 - smoothstep(edge_radius-.01,edge_radius,r)) * .27;
		inner = band(r, .742, .01);
	}
	// A faint blue wash, brighter toward the rim, so the area reads as a whole.
	float wash = smoothstep(0.2, 0.95, r) * (1.0 - smoothstep(0.95, 1.0, r)) * 0.22;
	// Mixed, not added, so the lines keep their colour on bright sand as well as on grass.
	float g = clamp(rings + runes, 0.0, 1.0);
	float b = clamp(star + inner * 0.8, 0.0, 1.0);
	vec3 col = mix(blue.rgb * 0.55, blue.rgb, b);
	col = mix(col, gold.rgb, g);
	float cover = clamp(max(g, b) + wash * 1.4, 0.0, 1.0);
	// Drawn in from the rim as fade rises, then dimmed as it falls.
	float edge = 1.0 - draw_in * 1.1;
	float drawn = smoothstep(edge, edge + 0.08, r);
	float impact = mix(1.0, afterglow, smoothstep(1.15, 1.75, spell_age));
	float show = drawn * fade * strength * pulse * impact;
	ALBEDO = col * (0.85 + 0.3 * pulse);
	ALPHA = clamp(cover * show, 0.0, 1.0);
}
