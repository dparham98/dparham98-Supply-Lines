shader_type spatial;
render_mode cull_disabled;
uniform sampler2D complexion : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D iris : source_color, filter_linear_mipmap_anisotropic;

// glTF stores V inverted. Finish.x selects skin (2), eye (3), light (>4)
// or the metallic weight. All other colors are baked on the face corners.
void fragment(){
    float finish = UV2.x;
    vec3 base = COLOR.rgb;
    if (finish > 1.5 && finish < 2.5) {
        base = texture(complexion, UV).rgb;
    } else if (finish >= 2.5 && finish < 3.5) {
        base = texture(iris, UV).rgb;
    }
    ALBEDO = base;
    ROUGHNESS = clamp(1.0 - UV2.y, 0.1, 1.0);
    METALLIC = finish <= 1.0 ? finish : 0.0;
    EMISSION = base * max(finish - 4.0, 0.0);
}
