extends Node3D

const INTENTS := {KEY_W: 1, KEY_D: 2, KEY_S: 3, KEY_A: 4, KEY_SPACE: 5}
const KEYS := [KEY_W, KEY_D, KEY_S, KEY_D, KEY_SPACE]

var history: Array[Dictionary] = []
var status: Label
var actor: Sprite3D
var target: Sprite3D
var sun: DirectionalLight3D
var panel: ColorRect

func _ready() -> void:
	build_scene()
	if OS.has_feature("web"):
		for frame in range(300):
			if JavaScriptBridge.eval("Boolean(window.crystalModule)"):
				break
			await get_tree().process_frame
	if not submit(0):
		get_tree().quit(1)
		return
	if "--scripted" in OS.get_cmdline_user_args():
		call_deferred("scripted_run")

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and INTENTS.has(event.physical_keycode):
		submit(INTENTS[event.physical_keycode])

func submit(intent: int) -> bool:
	var raw: Variant
	if OS.has_feature("web"):
		raw = JavaScriptBridge.get_interface("CrystalProbeWeb").exchange(intent)
	else:
		raw = ClassDB.class_call_static(&"CrystalProbe", &"exchange", intent)
	var response: Variant = JSON.parse_string(str(raw))
	if not response is Dictionary or not response.has("tick"):
		push_error("Semantic bridge response invalid: " + str(raw))
		return false
	history.append(response)
	var place: int = int(response.place)
	actor.position.x = -0.1 + 0.62 * (place - 1)
	target.visible = int(response.target) != 0
	status.text = "Lantern Ford   ·   Tile %d   ·   Tick %d" % [place, int(response.tick)]
	if target.visible:
		status.text += "   ·   Mote HP %d" % int(response.hp)
	status.text += "\nW/A/S/D move    Space attacks"
	var json := JSON.stringify(history)
	print("TRACE " + json)
	if OS.has_feature("web"):
		JavaScriptBridge.get_interface("document").body.dataset.crystal = json
	return true

func scripted_run() -> void:
	var args := OS.get_cmdline_user_args()
	var capture_index := args.find("--capture-dir")
	if capture_index >= 0:
		await capture(args[capture_index + 1].path_join("entry.png"))
	for key in KEYS:
		var event := InputEventKey.new()
		event.physical_keycode = key
		event.pressed = true
		Input.parse_input_event(event)
		await get_tree().process_frame
	if capture_index >= 0:
		var output := args[capture_index + 1]
		await capture(output.path_join("lit.png"))
		sun.light_energy = 0.22
		panel.color = Color("142b3c")
		await capture(output.path_join("dim.png"))
	get_tree().quit(0 if history.size() == 6 else 1)

func capture(path: String) -> void:
	await RenderingServer.frame_post_draw
	var png := get_viewport().get_texture().get_image()
	if png.save_png(path) != OK:
		push_error("Could not write capture: " + path)
		get_tree().quit(1)

func box(at: Vector3, size: Vector3, tint: Color, glow := false) -> void:
	var node := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	node.mesh = mesh
	var material := StandardMaterial3D.new()
	material.albedo_color = tint
	material.roughness = 0.95
	material.emission_enabled = glow
	if glow:
		material.emission = tint
		material.emission_energy_multiplier = 0.3
	node.material_override = material
	node.position = at
	add_child(node)

func marker(at: Vector3, tint: Color) -> Sprite3D:
	var stencil := [
		"..####..", ".######.", ".#o##o#.", ".######.",
		"..####..", ".######.", "..#..#..", "..#..#.."
	]
	var pixels := Image.create(8, 8, false, Image.FORMAT_RGBA8)
	pixels.fill(Color.TRANSPARENT)
	for y in range(8):
		for x in range(8):
			if stencil[y][x] != ".":
				pixels.set_pixel(x, y, Color("162533") if stencil[y][x] == "o" else tint)
	var sprite := Sprite3D.new()
	sprite.texture = ImageTexture.create_from_image(pixels)
	sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	sprite.pixel_size = 0.09
	sprite.position = at
	add_child(sprite)
	return sprite

func build_scene() -> void:
	box(Vector3(0, -0.16, 0), Vector3(11, 0.3, 8), Color("4b735f"))
	box(Vector3(0, -0.005, 1.1), Vector3(8.5, 0.05, 1.65), Color("a99e78"))
	box(Vector3(-2.8, 0.83, -1.22), Vector3(2.6, 1.65, 1.8), Color("687988"))
	box(Vector3(-2.8, 1.73, -1.22), Vector3(2.85, 0.22, 2.03), Color("34475b"))
	box(Vector3(-2.54, 0.51, -0.30), Vector3(0.62, 1.02, 0.10), Color("ffc65e"), true)
	marker(Vector3(-1.45, 0.40, 0.30), Color("68ebe2"))
	actor = marker(Vector3(0, 0.4, 1.0), Color("fff4dc"))
	target = marker(Vector3(2.55, 0.45, -0.30), Color("ff778a"))

	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52, -32, 0)
	sun.light_energy = 1.3
	sun.shadow_enabled = true
	add_child(sun)
	var environment := WorldEnvironment.new()
	environment.environment = Environment.new()
	environment.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.environment.ambient_light_color = Color("a3b8cb")
	environment.environment.ambient_light_energy = 0.42
	add_child(environment)

	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 11
	camera.position = Vector3(7.5, 8, 8)
	add_child(camera)
	camera.look_at(Vector3(0, 0.25, 0))
	camera.make_current()

	var overlay := CanvasLayer.new()
	add_child(overlay)
	panel = ColorRect.new()
	panel.position = Vector2(18, 18)
	panel.size = Vector2(440, 58)
	panel.color = Color("173044")
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.add_child(panel)
	status = Label.new()
	status.position = Vector2(10, 5)
	status.add_theme_font_size_override("font_size", 17)
	panel.add_child(status)
