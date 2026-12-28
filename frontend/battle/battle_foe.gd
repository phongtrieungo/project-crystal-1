# A06-S01 · Show one opponent on its ground pivot with a target marker. Presentation only: the
# core owns which targets exist and which one is chosen. This holds no bridge and sends no command.
extends Node3D

const UNIT := 32.0
var info: Dictionary
var target := ""
var sprite := Sprite3D.new()
var mark := Sprite3D.new()
var ring := MeshInstance3D.new()
var shadow := MeshInstance3D.new()


func setup(data: Dictionary, key: String, camera: Camera3D, order: int) -> void:
	info = data.foes[key]
	target = info.target
	name = target
	picture(sprite, data.sheets["foe." + key], order)
	picture(mark, data.sheets["mark.target"], 60)
	# The marker stays above every actor. Position alone tells which foe it belongs to.
	mark.no_depth_test = true
	shadow.mesh = disc(float(info.ring) / UNIT * (0.38 if info.stance == "hovering" else 0.46), 0.0)
	shadow.material_override = paint(Color(0.05, 0.08, 0.12, 0.65), 0)
	ring.mesh = disc(float(info.ring) / UNIT * 0.5 + 0.06, 0.09)
	ring.material_override = paint(Color("ffb747"), 1)
	for part: MeshInstance3D in [shadow, ring]:
		part.position.y = 0.03
		add_child(part)
	choose(false)
	settle(camera)


func picture(node: Sprite3D, sheet: Dictionary, order: int) -> void:
	var side := int(sheet.side)
	var raw := Marshalls.base64_to_raw(sheet.rgba).decompress(side * side * 4, FileAccess.COMPRESSION_DEFLATE)
	node.texture = ImageTexture.create_from_image(Image.create_from_data(side, side, false, Image.FORMAT_RGBA8, raw))
	node.pixel_size = 1.0 / UNIT
	node.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	node.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	node.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	node.render_priority = order
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)


# Align source pixels with the screen. Only the picture moves, never the pivot.
func settle(camera: Camera3D) -> void:
	var grain := camera.get_viewport().get_visible_rect().size.y / (camera.size * UNIT)
	var foot := camera.unproject_position(global_position)
	var shift := ((foot / grain).round() * grain - foot) / grain
	sprite.offset = Vector2(shift.x, float(info.side) / 2 - shift.y)
	mark.offset = Vector2(float(info.mark[0]) + shift.x, float(info.mark[1]) + 12 - shift.y)
	sprite.position = camera.global_basis.z * 2.0
	mark.position = camera.global_basis.z * 4.0


func choose(on: bool) -> void:
	mark.visible = on
	ring.visible = on


# Screen point under the marker tip.
func anchor(camera: Camera3D) -> Vector2:
	var grain := camera.get_viewport().get_visible_rect().size.y / (camera.size * UNIT)
	return camera.unproject_position(global_position) + Vector2(float(info.mark[0]), -float(info.mark[1])) * grain


static func disc(radius: float, wide: float) -> Mesh:
	if wide == 0:
		var flat := CylinderMesh.new()
		flat.top_radius = radius
		flat.bottom_radius = radius
		flat.height = 0.01
		return flat
	var band := TorusMesh.new()
	band.outer_radius = radius
	band.inner_radius = radius - wide
	band.rings = 40
	band.ring_segments = 4
	return band


static func paint(tint: Color, order: int) -> StandardMaterial3D:
	var ink := StandardMaterial3D.new()
	ink.albedo_color = tint
	ink.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ink.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ink.render_priority = order
	return ink
