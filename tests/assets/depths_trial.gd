extends "res://cave_trial.gd"

const Depths := preload("res://depths.gd")
const PROBES := {
	"entrance":[11,16,"exit"], "lava":[7,8,"danger"], "pool":[7,9,"water"],
	"mirror":[3,6,"mirror"], "restored":[3,6,"mirror"], "right":[19,6,"mirror"],
	"seal":[11,0,"exit"], "ruin":[7,12,"exit"], "contact":[7,4,"contact"]
}


func make_map(key: String) -> Cave:
	var room := Depths.new()
	room.dress(data.grids[key],key == "vault")
	return room


func draw_step(mode: String, i: int, fault := false) -> int:
	var room: Depths = maps[state.map]
	var daylight := mode == "day"
	camera.environment.ambient_light_energy = 0.72 if daylight else 0.28
	for node in get_children():
		if node is DirectionalLight3D: node.light_energy = 1.0 if daylight else 0.24
	torch.visible = mode != "low"
	room.apply_view(mode,int(state.flags),i,fault)
	if mode in ["reduced","low"]:
		check(not room.glow.visible and not room.sparks.visible,"effects still active")
	if mode == "low": check(not room.lamps.visible and not torch.visible,"local lights active")
	display(leader(),0)
	for cell: Vector2i in room.marks:
		var sign_node: Sprite3D = room.marks[cell]
		var anchor := Vector3(cell.x+0.5,0.86,cell.y+0.5)
		if cell.x == 7 and not room.ruin: anchor.x += 0.64
		sign_node.position = anchor+camera.global_basis.z*0.82
		var uv := camera.unproject_position(anchor)-Vector2(5.5,5.5)*scale_factor
		sign_node.offset = (uv.round()-uv)*Vector2(1,-1)/scale_factor
	var area := "Sentinel ruins" if room.ruin else "Echo Cave"
	hint.text = area+"     ·     "+mode.capitalize()+"     ·     "+str(scale_factor)+"×"
	var damage := int(data.trace[i].damage)
	if damage: hint.text += "     Heat   −%d   (trial)" % damage
	return damage


# Match lit and dark pixels using luminance only. Check the actual framebuffer.
func readable(key: String) -> bool:
	var frame := get_viewport().get_texture().get_image()
	var probe: Array = PROBES[key]
	var anchor := Vector3(probe[0]+0.5,0.86,probe[1]+0.5)
	if key in ["lava","pool"]: anchor.x += 0.64
	var start := Vector2i((camera.unproject_position(anchor)-Vector2(5.5,5.5)*scale_factor).round())
	for y in 11:
		for x in 11:
			var bright := false
			if x in range(2,9) and y in range(2,9):
				bright = Depths.GLYPHS[probe[2]][y-2][x-2] == "1"
			for dx in scale_factor:
				for dy in scale_factor:
					var pixel := start+Vector2i(x,y)*scale_factor+Vector2i(dx,dy)
					var value := frame.get_pixelv(pixel).get_luminance()
					if (bright and value < 0.8) or (not bright and value > 0.2): return false
	return true


func edge_visible(key: String) -> bool:
	var frame := get_viewport().get_texture().get_image()
	var probe: Array = PROBES[key]
	if key in ["lava","pool"]:
		for j in 3:
			var point := Vector3(7,0.135,probe[1]+0.17+j/3.0)
			if frame.get_pixelv(Vector2i(camera.unproject_position(point))).get_luminance() < 0.75:
				return false
	return true


func replay() -> void:
	var args := OS.get_cmdline_user_args()
	var preview := not args.is_empty()
	var passed := 0
	var shapes := []
	for pattern: Array in Depths.GLYPHS.values():
		check(not shapes.has(pattern),"duplicate glyph")
		shapes.append(pattern)
	for mode: String in (args if preview else PackedStringArray(["day","dim","reduced","low"])):
		for zoom in ([2] if preview else [1,2]):
			scale_factor = zoom
			native("start %d" % data.profile)
			var history := ""
			for i in data.trace.size():
				var step: Dictionary = data.trace[i]
				state = native(step.command)
				if state != step.row:
					push_error("native divergence at ",i)
					get_tree().quit(1)
					return
				var key: String = step.label
				if key == "lava" and mode == "low" and not preview:
					draw_step(mode,i,true)
					await inspect_frame("fault")
					check(readable(key) and not edge_visible(key),"missed isolated boundary fault")
				var shown := draw_step(mode,i)
				check(shown == (2 if key == "lava" else 0) and hint.text.contains("Heat   −2") == (shown == 2),"damage cue")
				var tag := mode+"-"+key if key != "" and not preview else ""
				var lost := await inspect_frame(tag)
				check(lost == 0,"actor hidden %s %d %d" % [mode,i,lost])
				if key != "": check(readable(key) and edge_visible(key),"cue %s %s %dx" % [key,mode,zoom])
				history += "%s/%d/%d/%d\n" % [state.bytes,state.event,state.status,shown]
				if preview: await get_tree().create_timer(1.1 if key else 0.21).timeout
			check(history.sha256_text() == data.digest,"replay mismatch")
			passed += 1
	if not failed: print("A05-S03 passed ",passed)
	get_tree().quit(1 if failed else 0)
