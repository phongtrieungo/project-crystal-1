# CH01-04 · A04-S01 buildings with a low footing that survives the cutaway.
extends "res://exteriors.gd"

# Skins recolor one material without changing which modules are assembled.
var roof_skin := "house"
var crest_skin := "house"
var shared: Dictionary


func pigment(key: String, x: int, y: int) -> Color:
	var plan := kind
	if key == "tile": kind = roof_skin
	if key == "crest": kind = crest_skin
	var tint := super.pigment(key, x, y)
	kind = plan
	return tint


func paint(key: String) -> StandardMaterial3D:
	if key in ["tile", "crest"]: return super.paint(key)
	if not shared.has(key):
		shared[key] = super.paint(key)
	return shared[key]


func raise(style: String, width: int, depth: int) -> void:
	build(style, width, depth)
	var r := width / 2
	if style == "shop":
		# Lift the awning so the field camera sees the door from its own step.
		for piece: Node3D in shell.get_children():
			if is_equal_approx(piece.rotation.x, 0.19): piece.position += Vector3(0, 0.2, -0.16)
	for x in range(-r, r + 1):
		for z in range(1 - depth, 1):
			if x == 0 and z == 0: continue
			if absi(x) == r or z in [0, 1 - depth]:
				block(self, Vector3(x, 0.1, z), Vector3(0.98, 0.2, 0.98), "stone")


func cut(away: bool) -> void:
	shell.visible = not away
	rear.visible = not away


# Peak height over one footprint row, including the ridge and any chimney.
func peak(x: int, z: int, depth: int) -> float:
	var run := depth * 0.5
	var mid := -(depth - 1) * 0.5
	if kind == "inn" and x in [-2, -1] and z in [-2, -1]: return 4.85
	return 3.0 + maxf(0, run - absf(z - mid) + 0.5) * 0.64
