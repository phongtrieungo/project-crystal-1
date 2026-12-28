# A06-S01 · stand a mixed formation against the four heroes and measure what the player can see.
extends "res://battle_trial.gd"

const BattleFoe := preload("res://battle_foe.gd")
# Feet in source pixels from the middle of the picture. A layout for review, not an encounter.
const FORMATIONS := {
	"patrol": {"reed-prowler": [-104, 40], "reed-moth": [-60, -20], "silt-moth": [-34, 76]},
	"mixed": {"resonant-warden": [-122, 40], "reed-moth": [-36, -30], "silt-moth": [-6, 62], "reed-prowler": [-62, 86]}}
# Reedwood by day and the Warden's chamber in the dark.
const GROUNDS := {"wood": Vector3(14.2, 0, 18.3), "vault": Vector3(7.2, 0, 6.0)}
const APART := 24.0  # One marker width. Closer anchors point at two foes at once.
static var scene := 0
var opponents: Array = []
var plan: Dictionary
var chosen := 0


func stage() -> void:
	# Fill the whole window, so one source pixel lands on a whole number of screen pixels.
	get_window().content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
	plan = fight.scenes[scene]
	fight.field = plan.field
	middle = GROUNDS[plan.ground]
	super.stage()
	if view_key != plan.ground:
		fail("the core refused the %s position" % plan.ground)
		return
	foe.hide()
	var right := Vector3(1, 0, -1).normalized()
	var down := Vector3(1, 0, 1).normalized()
	var spots: Dictionary = plan.get("spots", FORMATIONS[plan.formation])
	var data: Dictionary = preload("res://foe_cast.gd").DATA
	var center := middle - right * 0.45 - down * 0.45 + down * -0.5 / tan(deg_to_rad(40.0))
	var order := spots.keys()
	order.sort_custom(func(a: String, b: String) -> bool: return spots[a][1] < spots[b][1])
	for key: String in order:
		var one := BattleFoe.new()
		island.add_child(one)
		one.position = center + (right * float(spots[key][0]) + down * float(spots[key][1]) / sin(deg_to_rad(40.0))) / 32
		one.setup(data, key, town_camera, 10 + opponents.size())
		# A review fault. A foe the color of its surroundings must fail the edge check.
		if plan.get("hidden", "") == one.target:
			var flat: Image = one.sprite.texture.get_image()
			for y in flat.get_height():
				for x in flat.get_width():
					if flat.get_pixel(x, y).a > 0: flat.set_pixel(x, y, Color("6ea565"))
			one.sprite.texture = ImageTexture.create_from_image(flat)
		opponents.append(one)


func fail(text: String) -> void:
	push_error(text)
	print("A06-S01 FAILED ", text)
	get_tree().quit(1)


func shot() -> Image:
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	image.convert(Image.FORMAT_RGBA8)
	return image


# Pixels that change when one thing disappears, as a mask.
func difference(a: Image, b: Image) -> Dictionary:
	var one := a.get_data()
	var two := b.get_data()
	var wide := a.get_width()
	var mask := {}
	for i in range(0, one.size(), 4):
		if one[i] != two[i] or one[i + 1] != two[i + 1] or one[i + 2] != two[i + 2]:
			mask[Vector2i(i / 4 % wide, i / 4 / wide)] = true
	return mask


# Share of the outer edge that stands out from what is behind it.
func edge(mask: Dictionary, image: Image, grain: int) -> float:
	var clear := 0
	var total := 0
	for at: Vector2i in mask:
		for step: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var out := at + step
			if mask.has(out) or not Rect2i(Vector2i.ZERO, image.get_size()).has_point(out): continue
			total += 1
			var behind := image.get_pixelv(out)
			var best := 0.0
			for depth in 3:
				var inside := at - step * depth * grain
				if mask.has(inside):
					var tint := image.get_pixelv(inside)
					best = maxf(best, Vector3(tint.r - behind.r, tint.g - behind.g, tint.b - behind.b).length())
			if best >= 0.25: clear += 1
	return float(clear) / maxi(1, total)


func run() -> void:
	var args := OS.get_cmdline_user_args()
	caption.text = ""
	if "--play" in args:
		help.text = "Left and Right   Choose a target        Enter   Next place        Esc   Quit"
		reset()
		pick(0)
		return
	for one in opponents:
		var unit: float = get_viewport().get_visible_rect().size.y / (town_camera.size * 32)
		var tip: Vector2 = one.anchor(town_camera)
		if not get_viewport().get_visible_rect().encloses(Rect2(tip - Vector2(12, 24) * unit, Vector2(24, 24) * unit)):
			fail("target marker leaves the screen: " + one.target)
			return
		for other in opponents:
			if one == other: break
			var gap: float = one.anchor(town_camera).distance_to(other.anchor(town_camera)) * town_camera.size * 32 / get_viewport().get_visible_rect().size.y
			if gap < APART:
				fail("target anchors overlap: %s and %s are %.0f pixels apart" % [other.target, one.target, gap])
				return
	if DisplayServer.get_name() == "headless":
		print("A06-S01 ", JSON.stringify({"targets": opponents.map(func(o: Node3D) -> String: return o.target)}))
		get_tree().quit()
		return
	Engine.time_scale = 0
	help.text = ""
	for hero in heroes: hero.play("ready")
	var full := await shot()
	var grain := roundi(full.get_height() / (town_camera.size * 32))
	if not difference(full, await shot()).is_empty():
		fail("the scene moves while it is measured")
		return
	var rows := {}
	for one in opponents:
		one.shadow.hide()
		var with := await shot()
		one.sprite.hide()
		var mask := difference(with, await shot())
		one.sprite.show()
		one.shadow.show()
		one.mark.show()
		var marked := await shot()
		var arrow := difference(marked, full)
		one.ring.show()
		var circled := difference(await shot(), marked)
		if args[0] != "-": await capture_png(args[0].path_join("%s-%s-%dx-%s.png" % [plan.ground, plan.formation, grain, one.target]))
		one.choose(false)
		var data: Dictionary = preload("res://foe_cast.gd").DATA
		rows[one.target] = {
			"visible": float(mask.size()) / (int(data.sheets["foe." + str(data.foes.find_key(one.info))].solid) * grain * grain),
			"edge": edge(mask, with, grain),
			"marker": float(arrow.size()) / (int(data.sheets["mark.target"].solid) * grain * grain),
			"marker_edge": edge(arrow, marked, grain), "ring": circled.size() / float(grain * grain)}
	print("A06-S01 ", JSON.stringify({"scale": grain, "size": [full.get_width(), full.get_height()], "requests": requests, "foes": rows}))
	get_tree().quit()


func pick(step: int) -> void:
	opponents[chosen].choose(false)
	chosen = posmod(chosen + step, opponents.size())
	opponents[chosen].choose(true)
	caption.text = str(opponents[chosen].target).capitalize()


func _physics_process(delta: float) -> void:
	if "--play" in OS.get_cmdline_user_args():
		for hero in heroes: hero.advance(delta)


func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo: return
	if event.keycode == KEY_ESCAPE: get_tree().quit()
	elif event.keycode == KEY_RIGHT: pick(1)
	elif event.keycode == KEY_LEFT: pick(-1)
	elif event.keycode == KEY_ENTER:
		scene = (scene + 1) % fight.scenes.size()
		get_tree().reload_current_scene()
