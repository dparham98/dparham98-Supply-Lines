shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled;

instance uniform float layer_seed = 0.0;
instance uniform float fade = 1.0;
varying vec3 cloud_coord;
varying vec3 local_view;

float roll(vec3 p) {
	return sin(p.x + sin(p.z)) * cos(p.y - p.z * .76);
}

float hash3(vec3 p) {
	p = fract(p * .1031);
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

float noise3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	vec2 z0 = mix(vec2(hash3(i), hash3(i+vec3(0,1,0))),
		vec2(hash3(i+vec3(1,0,0)), hash3(i+vec3(1,1,0))), f.x);
	i.z += 1.0;
	vec2 z1 = mix(vec2(hash3(i), hash3(i+vec3(0,1,0))),
		vec2(hash3(i+vec3(1,0,0)), hash3(i+vec3(1,1,0))), f.x);
	return mix(mix(z0.x,z0.y,f.y), mix(z1.x,z1.y,f.y), f.z);
}

void vertex() {
	cloud_coord = VERTEX;
	// Work in the original sphere space so even a wide, low bank has a broad feathered silhouette.
	local_view = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz - VERTEX;
	float t = TIME * .36 + layer_seed;
	float lobe = .13 * roll(VERTEX * 3.2 + vec3(t, 0., -t * .3));
	lobe += .055 * roll(VERTEX * 6.3 + vec3(.7, t, 0.));
	VERTEX += NORMAL * lobe;
}

void fragment() {
	float t = TIME * .29 + layer_seed;
	vec3 q = cloud_coord * vec3(3.3, 2.65, 3.0);
	float billow = .55 * roll(q + vec3(t, 0., -t * .3)) + .28 * roll(q * 2.0 - t * .65);
	vec3 drift = vec3(t * .28, -t * .08, t * .12);
	float vapor = .71 * noise3(q * .91 + drift) + .29 * noise3(q * 2.3 - drift);
	float veil = smoothstep(.19, .78, vapor + .10 * billow);
	float facing = dot(normalize(cloud_coord), normalize(local_view));
	float soft_edge = smoothstep(.05, .77, facing);
	float pearl = clamp(.5 + cloud_coord.y * .34 + billow * .3, 0.0, 1.0);
	ALBEDO = mix(vec3(.46, .56, .65), vec3(1.22, 1.18, 1.07), pearl);
	ALPHA = (.025 + .30 * veil) * soft_edge * fade;
}
