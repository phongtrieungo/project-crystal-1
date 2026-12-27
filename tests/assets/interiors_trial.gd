# A04-S02 · isolated Chapter 01 field views, no campaign service state.
extends "res://forest_trial.gd"

const Room := preload("res://interiors.gd")
const SCREEN := Vector2i(768,480)
const PANEL := 512
var failed := false
var actions := []


func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failed = true


func shot() -> Image:
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	return view.get_texture().get_image()


func tap(code: Key) -> void:
	for down in [true,false]:
		var key := InputEventKey.new()
		key.keycode = code
		key.pressed = down
		view.push_input(key,true)


func caption(parent: Control, value: String, size: int, tint: String) -> Label:
	var text := Label.new()
	text.text = value
	text.add_theme_font_size_override("font_size",size)
	text.add_theme_color_override("font_color",Color(tint))
	parent.add_child(text)
	return text


func panel(plan: Dictionary, kit: Room, size: int) -> PanelContainer:
	var backing := PanelContainer.new()
	view.add_child(backing)
	backing.position = Vector2(PANEL+4,24)
	backing.size = Vector2(SCREEN.x-PANEL-20,SCREEN.y-48)
	var style := StyleBoxFlat.new()
	style.bg_color = Color("17263c")
	style.border_color = Color("d49857")
	style.set_border_width_all(2)
	style.set_content_margin_all(16)
	backing.add_theme_stylebox_override("panel",style)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation",14)
	backing.add_child(column)
	caption(column,plan.room.name,size,"ffda89")
	column.add_child(HSeparator.new())
	caption(column,Room.ROOMS[plan.key][3],size,"fff3db")
	var button := Button.new()
	button.text = "Interact"
	button.custom_minimum_size.y = 52
	button.add_theme_font_size_override("font_size",size)
	button.pressed.connect(func(): actions.append(kit.signboard.get_meta("point")))
	column.add_child(button)
	caption(column,"Enter to select",size,"cbe2de")
	column.add_spacer(false)
	var leave := Button.new()
	leave.text = "South exit"
	leave.custom_minimum_size.y = 52
	leave.add_theme_font_size_override("font_size",size)
	leave.pressed.connect(func(): actions.append(kit.sill.get_meta("point")))
	column.add_child(leave)
	button.focus_next = button.get_path_to(leave)
	leave.focus_next = leave.get_path_to(button)
	caption(column,"Lantern Ford",size,"fff3db")
	button.grab_focus()
	return backing


func layout(backing: PanelContainer) -> void:
	var box := backing.get_global_rect()
	check(Rect2(Vector2.ZERO,SCREEN).encloses(box),"panel overflow")
	for child in backing.get_child(0).get_children():
		if child is Label or child is Button:
			var font: Font = child.get_theme_font("font")
			var width := font.get_string_size(child.text,HORIZONTAL_ALIGNMENT_LEFT,-1,
				child.get_theme_font_size("font")).x
			check(width <= child.size.x and box.encloses(child.get_global_rect()),"clipped "+child.text)
			if child is Button and child.text == "Interact":
				check(child.has_focus(),"lost service focus")


func stage(plan: Dictionary, size: int) -> void:
	var kit := Room.new()
	board.add_child(kit)
	kit.compose(plan.key,plan.room,plan.end)
	check(kit.service == plan.point and kit.sill.get_meta("point") == plan.key+"."+plan.key,"wrong binding")
	var arrival: Array = plan.path.front()
	var threshold := Vector3(arrival[0]+0.5,-0.04,arrival[1]+1.5)
	check(kit.sill.global_position.is_equal_approx(threshold),"shifted exit")
	for cell: Vector2i in kit.modules:
		var unit: Node3D = kit.modules[cell]
		check(Vector2i(floori(unit.position.x),floori(unit.position.z)) == cell,"misplaced prop")
	for z in plan.room.grid.size():
		for x in plan.room.grid[z].length():
			check(kit.modules.has(Vector2i(x,z)) == (plan.room.grid[z][x] == "B"),"wrong prop tile")
	for point: Array in plan.path:
		check(not kit.modules.has(Vector2i(point[0],point[1])),"blocked return")
	if plan.key == "shop":
		for x in range(1,7):
			var counter: Node3D = kit.modules[Vector2i(x,3)]
			check(counter.get_meta("point") == kit.service,"wrong counter")
	for corner in [Vector3.ZERO,Vector3(11,0,0),Vector3(0,0,9),Vector3(11,0,9),Vector3(0,3,0)]:
		check(Rect2(0,0,PANEL,SCREEN.y).has_point(camera.unproject_position(corner)),"camera crop")
	var npc := stamp(Room.ROOMS[plan.key][2],"host")
	var origin := anchor(npc,[kit.npc.x,kit.npc.y],1)
	var image := npc.texture.get_image()
	var actor := stamp("leader"+str(int(plan.face)),"actor")
	var foot := anchor(actor,plan.path.back(),1)
	actor.hide()
	var ui := panel(plan,kit,size)
	await process_frame
	await process_frame
	layout(ui)
	if plan.key == "shop":
		var obstruction := Node3D.new()
		kit.add_child(obstruction)
		obstruction.position = Vector3(6.5,0,3.5)
		kit.shelf(obstruction)
		var lost := mismatch(await shot(),image,origin,1)
		print("Misplaced shelf hid ",lost," vendor pixels")
		check(lost > 0,"missed hidden vendor")
		obstruction.free()
	var hidden := mismatch(await shot(),image,origin,1)
	actor.show()
	var frame := await shot()
	# Allow only the natural silhouette intersection at adjacent cells.
	# No furnishing may cover a host, even at pixels under the leader.
	var leader := actor.texture.get_image()
	var overlap := 0
	for y in image.get_height():
		for x in image.get_width():
			var point := origin+Vector2i(x,y)-foot
			if Rect2i(Vector2i.ZERO,leader.get_size()).has_point(point) and leader.get_pixelv(point).a > 0 and image.get_pixel(x,y).a > 0:
				image.set_pixel(x,y,Color.TRANSPARENT)
				overlap += 1
	check(overlap < 12 and mismatch(frame,image,origin,1) == 0,"host obscured")
	print("Adjacent sprite overlap ",overlap)
	var clipped := mismatch(frame,leader,foot,1)
	print(plan.key," ",size," lost NPC ",hidden," actor ",clipped)
	check(hidden == 0 and clipped == 0,"occluded "+plan.key)
	check(frame.save_png("res://%s-%d.png" % [plan.key,size]) == OK,"capture failed")
	tap(KEY_ENTER)
	await process_frame
	tap(KEY_TAB)
	await process_frame
	var focus := view.gui_get_focus_owner()
	check(focus is Button and focus.text == "South exit","return focus")
	tap(KEY_ENTER)
	await process_frame
	check(actions == [kit.service,kit.entrance],"wrong intent count or order")
	ui.free()
	actor.free()
	npc.free()
	kit.free()


func run() -> void:
	fixture = JSON.parse_string(FileAccess.get_file_as_string("res://scene.json"))
	root.add_child(view)
	view.size = SCREEN
	view.own_world_3d = true
	view.add_child(camera)
	view.add_child(props)
	view.add_child(board)
	var sun := DirectionalLight3D.new()
	view.add_child(sun)
	sun.rotation_degrees = Vector3(-52,-32,0)
	sun.light_color = Color("ffdbad")
	var ambient := Environment.new()
	ambient.background_mode = Environment.BG_COLOR
	ambient.background_color = Color("10192b")
	ambient.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	ambient.ambient_light_color = Color("ebd6ff")
	ambient.ambient_light_energy = 0.58
	camera.environment = ambient
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = SCREEN.y/32.0
	var focus := Vector3(5.5,1.1,4.5)
	camera.position = focus + (Vector3(1,0,1).normalized()*cos(ELEVATION) + Vector3.UP*sin(ELEVATION))*48
	camera.look_at(focus)
	camera.h_offset = 4
	camera.current = true
	var intents := {}
	for value in fixture.sizes:
		var rooms := {}
		for plan: Dictionary in fixture.plans:
			actions = []
			await stage(plan,int(value))
			rooms[plan.key] = actions
		intents[str(int(value))] = rooms
	print(intents)
	var out := FileAccess.open("res://intents.json",FileAccess.WRITE)
	out.store_string(JSON.stringify(intents))
	out.close()
	quit(1 if failed else 0)
