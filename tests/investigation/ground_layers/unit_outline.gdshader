shader_type spatial;
// Prototype: a dark outline, drawn as the model's back faces pushed out along their normals.
render_mode unshaded, cull_front, shadows_disabled, fog_disabled;
uniform float width = 0.014;
uniform vec4 outline_color : source_color = vec4(0.03, 0.03, 0.04, 1.0);
void vertex() {
 // Keep the line about the same width on screen whatever the model's scale or the zoom.
 float depth = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
 VERTEX += NORMAL * width * depth / 40.0 / length(MODEL_MATRIX[0].xyz);
}
void fragment() { ALBEDO = outline_color.rgb; }
