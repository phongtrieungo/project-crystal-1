extends "res://route.gd"

const KEYS := {"N":KEY_UP,"E":KEY_RIGHT,"S":KEY_DOWN,"W":KEY_LEFT,"A":KEY_ENTER}
var captures := {}
var checks := 0
var moving_checks := 0


func _ready() -> void:
	super()
	call_deferred("replay")


func tap(code: Key) -> void:
	for down in [true,false]:
		var event := InputEventKey.new()
		event.keycode = code
		event.pressed = down
		get_viewport().push_input(event)


func consistent() -> bool:
	return town.gate.is_visible_in_tree() == (not bool(native("inspect").quest.crossing_open))


func observe(label: String) -> bool:
	await RenderingServer.frame_post_draw
	var frame := get_viewport().get_texture().get_image()
	var node := town.hero
	var scale := 2 if town.room.visible else 1
	var foot := town.camera.unproject_position(node.global_position)
	var origin := Vector2i(foot.round())-Vector2i(16,48)*scale
	var source := node.texture.get_image()
	var base := Vector2i(node.frame%8*32,node.frame/8*48)
	# Confirm the gate itself is painted, independently of the node flag.
	if label.contains("-7-"):
		var bars := 0
		var at := Vector2i(town.camera.unproject_position(town.gate.global_position+Vector3.UP*0.54))
		for dy in range(-27,28):
			for dx in range(-32,33):
				var rgb := frame.get_pixelv(at+Vector2i(dx,dy))
				if abs(rgb.r8-170)<5 and abs(rgb.g8-38)<5 and abs(rgb.b8-56)<5:
					bars += 1
		if (bars > 70) != (not bool(state.quest.crossing_open)):
			print("Gate disagreement ",label," ",bars)
			return false
	var lost := 0
	for y in 48:
		for x in 32:
			var expected := source.get_pixelv(base+Vector2i(x,y))
			if expected.a < 1: continue
			for dy in scale:
				for dx in scale:
					var pt := origin+Vector2i(x,y)*scale+Vector2i(dx,dy)
					if not Rect2i(0,0,960,720).has_point(pt): return false
					var got := frame.get_pixelv(pt)
					if maxi(abs(got.r8-expected.r8),maxi(abs(got.g8-expected.g8),abs(got.b8-expected.b8))) > 5:
						lost += 1
	if label == "stride":
		moving_checks += 1
	else:
		checks += 1
	if label != "stride" and not captures.has(label):
		captures[label] = true
		if frame.save_png("res://%s.png" % label) != OK: return false
	if lost: print("Missing pixels ",label," ",lost)
	return lost == 0


func replay() -> void:
	var steps: Array = JSON.parse_string(FileAccess.get_file_as_string("res://steps.json"))
	var rows := []
	var ok := true
	for light: String in ["day","night"]:
		start()
		if light == "night": tap(KEY_L)
		if town.dark != (light == "night") or state != steps[1].row:
			get_tree().quit(1)
			return
		var before := native("inspect")
		if not await observe(light+"-edge"): ok = false
		for i in range(2,steps.size()):
			var step: Dictionary = steps[i]
			if step.row.status == 23:
				town.gate.visible = false
				if consistent() or native("inspect") != before:
					get_tree().quit(1)
					return
				print(light," rejected false open bridge")
			last_command = ""
			tap(KEYS[step.key])
			if last_command != step.command or state != step.row:
				print("Divergence ",i," ",last_command," ",state)
				get_tree().quit(1)
				return
			var crossed := false
			while moving:
				await get_tree().process_frame
				if state.place == 9 and not crossed and town.hero.position.z >= 13:
					crossed = true
					if not await observe(light+"-crossing"): ok = false
				elif moving and not await observe("stride"):
					print("Occlusion toward ",state.place," at ",town.hero.position)
					ok = false
			if state.place == 9 and not crossed: ok = false
			if not town.room.visible and not consistent(): ok = false
			var label := "%s-%d-%d" % [light,state.place,state.quest.crossing_open]
			if not await observe(label): ok = false
			before = native("inspect")
			if before != step.snapshot: ok = false
			rows.append(state)
	tap(KEY_R)
	if state != steps[1].row or not consistent() or town.room.visible: ok = false
	print("Stride samples ",moving_checks)
	print("Route observations ",checks," responses ",rows.size())
	get_tree().quit(0 if ok else 1)
