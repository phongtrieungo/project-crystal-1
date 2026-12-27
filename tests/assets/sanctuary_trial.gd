# A05-S02 · synthetic galleries. No field bridge is loaded into this process.
extends Node3D

const Room := preload("res://sanctuary.gd")
const EXPECT := {
	"closed":["raised","raised","barred","latched","dormant"],
	"west":["pressed","raised","barred","latched","dormant"],
	"east":["raised","pressed","barred","latched","dormant"],
	"clear":["pressed","pressed","clear","latched","dormant"],
	"lit":["pressed","pressed","clear","latched","lit"],
	"opened":["pressed","pressed","clear","empty","lit"],
	"restored":["pressed","pressed","clear","empty","lit"]
}
var rooms: Array[Room] = []
var camera := Camera3D.new()
var sun := DirectionalLight3D.new()
var states: Dictionary
var preview := false
var index := 0
var failed := false


func _ready() -> void:
	states = JSON.parse_string(FileAccess.get_file_as_string("res://states.json"))
	for broken in [true,false]:
		var room := Room.new()
		add_child(room)
		room.build(broken)
		rooms.append(room)
	add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.current = true
	var focus := Vector3(0,1.35,0)
	var angle := deg_to_rad(40.0)
	camera.position = focus+(Vector3(1,0,1).normalized()*cos(angle)+Vector3.UP*sin(angle))*48
	camera.look_at(focus)
	camera.environment = Environment.new()
	camera.environment.background_mode = Environment.BG_COLOR
	camera.environment.background_color = Color("151328")
	camera.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	camera.environment.ambient_light_color = Color("cbbbea")
	add_child(sun)
	sun.rotation_degrees = Vector3(-50,-28,0)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 64
	sun.shadow_opacity = 0.68
	sun.light_color = Color("ffcc98")
	preview = "--preview" in OS.get_cmdline_user_args()
	if preview: show_case()
	else: call_deferred("replay")


func setup(room: Room, zoom: int, night: bool) -> void:
	for node in rooms: node.visible = node == room
	camera.size = 864.0/(32*zoom)
	camera.environment.ambient_light_energy = 0.35 if night else 0.72
	sun.light_energy = 0.46 if night else 1.0


func show_case() -> void:
	var room := rooms[index/7]
	setup(room,2,false)
	var key: String = EXPECT.keys()[index%7]
	room.present.callv(states[key])
	get_window().title = ("Ruin" if room.ruin else "Temple")+" · "+key+" · Left / Right"


func _unhandled_key_input(event: InputEvent) -> void:
	if not preview or not event is InputEventKey or not event.pressed or event.echo: return
	if event.keycode in [KEY_LEFT,KEY_RIGHT]:
		index = posmod(index+(1 if event.keycode == KEY_RIGHT else -1),14)
		show_case()


func check(ok: bool, detail: String) -> void:
	if not ok:
		push_error(detail)
		failed = true


func matches(room: Room, key: String) -> bool:
	var i := 0
	for prop: String in ["left","right","gate","chest","altar"]:
		var selected := room.get_node_or_null(prop+"/"+EXPECT[key][i])
		if not selected or not selected.is_visible_in_tree(): return false
		for child in room.get_node(prop).get_children():
			if child is MeshInstance3D: continue
			if child != selected and child.is_visible_in_tree(): return false
		i += 1
	return true


func capture(path := "") -> Image:
	await RenderingServer.frame_post_draw
	var frame := get_viewport().get_texture().get_image()
	if path != "":
		check(frame.save_png("res://"+path+".png") == OK,"capture failed")
	return frame


func replay() -> void:
	check(not ClassDB.class_exists(&"CrystalFrontendBridge"),"unexpected reward channel")
	var count := 0
	for room in rooms:
		for zoom in [1,2]:
			for night in [false,true]:
				setup(room,zoom,night)
				var tag := ("ruin" if room.ruin else "temple")+str(zoom)+("n" if night else "d")
				room.present.callv(states.closed)
				var baseline := await capture(tag+"-closed")
				var sky := baseline.get_pixel(0,0)
				for x in baseline.get_width():
					check(baseline.get_pixel(x,0) == sky and baseline.get_pixel(x,baseline.get_height()-1) == sky,"cropped height")
				for y in baseline.get_height():
					check(baseline.get_pixel(0,y) == sky and baseline.get_pixel(baseline.get_width()-1,y) == sky,"cropped width")
				for i in 5:
					var isolated: Array = states.closed.duplicate()
					isolated[i] = true
					room.present.callv(isolated)
					var changed := await capture()
					check(changed.get_data() != baseline.get_data(),tag+" hidden prop "+str(i))
				for key: String in ["closed","west","east","clear","lit","opened"]:
					room.present.callv(states[key])
					check(matches(room,key),tag+" "+key)
				var opened := await capture(tag+"-opened")
				room.present.callv(states.closed)
				check((await capture()).get_data() == baseline.get_data(),"stale reset")
				# Model a loader that dropped just the saved chest bit.
				var stale: Array = states.restored.duplicate()
				stale[3] = false
				room.present.callv(stale)
				var wrong := await capture(tag+"-fault")
				check(not matches(room,"restored") and wrong.get_data() != opened.get_data(),"missed stale chest")
				room.present.callv(states.restored)
				var restored := await capture(tag+"-restored")
				check(matches(room,"restored") and restored.get_data() == opened.get_data(),tag+" restore mismatch")
				count += 1
	if not failed: print("A05-S02 passed ",count)
	get_tree().quit(1 if failed else 0)
