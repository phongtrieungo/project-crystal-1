shader_type spatial;
render_mode unshaded, cull_disabled;

// UV spans the whole connected water plane, including the static banks.
uniform sampler2D delta_map : source_color, filter_nearest, repeat_disable;
uniform sampler2D currents : filter_nearest, repeat_enable;
uniform int phase;
uniform bool reduced;
uniform bool reflections;

void fragment() {
	vec4 base = texture(delta_map, UV);
	vec3 color = base.rgb;
	if (base.a > 0.0) {
		vec2 pixel = floor(UV * vec2(textureSize(delta_map, 0))) + 0.5;
		float offset = float(phase) * 2.0;
		// Stagger the ripple rows across the width of the estuary.
		float stagger = mod(floor(pixel.x / 32.0) * 13.0, 32.0);
		vec2 flow = (pixel - vec2(0.0, offset + stagger)) / 32.0;
		float ripple = texture(currents, flow).r;
		bool surf = base.a > 0.4 && base.a < 0.6;
		vec3 crest = surf ? vec3(1.0, 0.97, 0.85) : vec3(0.49, 0.88, 0.84);
		float strength = surf ? 0.94 : (base.a < 0.4 ? 0.14 : 0.52);
		color = mix(color, crest, ripple * strength * (reduced ? 0.55 : 1.0));
		// Reflected sky glints travel across the current. No screen copy.
		if (reflections && !reduced && base.a > 0.6) {
			float glint = texture(currents, (pixel.yx + vec2(0.0, offset + floor(pixel.y/32.0)*7.0)) / 32.0).g;
			color = mix(color, vec3(1.0, 0.98, 0.81), glint * 0.88);
		}
	}
	ALBEDO = color;
}
