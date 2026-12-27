# Reuse the A03 billboard snap and opaque-pixel comparison.
extends "res://forest_trial.gd"

const Kit := preload("res://exteriors.gd")
const PORTAL := Vector3(5.5,0,6.5)
const PHOTO := Vector2i(424,352)
var sun := DirectionalLight3D.new()
var ambient := Environment.new()
var failed := false
var sheet := Image.create(PHOTO.x*2,PHOTO.y*2,false,Image.FORMAT_RGBA8)


func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		failed = true


func shot() -> Image:
	view.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	return view.get_texture().get_image()


func aligned(kit: Kit, end: Array) -> bool:
	var center := kit.sill.to_global(Vector3.UP*kit.sill.mesh.size.y/2)
	# Map back from the native standing tile, independently on each side.
	var approach := PORTAL + Vector3(0,0,1 if end[0] == "ford" else -1)
	var native := center-approach+Vector3(end[3]+0.5,0,end[4]+0.5)
	return native.is_equal_approx(Vector3(end[1]+0.5,0,end[2]+0.5))


func geometry(kit: Kit, plan: Dictionary) -> void:
	kit.sill.position.x += 0.25
	check(not aligned(kit,plan.ends[0]),"missed shifted entrance")
	print(plan.style, " rejected off-grid sill ", plan.ends[0].slice(1,3), " +0.25 X")
	kit.sill.position.x -= 0.25
	for end: Array in plan.ends:
		check(aligned(kit,end),"threshold drift")
	var solid := []
	for slab in kit.floor_tiles:
		var point: Vector3 = slab.global_position-PORTAL
		var cell := [point.x+plan.ends[0][1],point.z+plan.ends[0][2]]
		check(slab.mesh.size.x == 1 and slab.mesh.size.z == 1,"wrong footprint")
		solid.append(cell)
	check(solid.size() == plan.solid.size() and plan.solid.all(func(c): return solid.has(c)), "collision drift")
	var pivot := kit.hinge.global_position
	check(kit.leaf.global_position.is_equal_approx(PORTAL+Vector3.UP),"leaf not centered")
	kit.hinge.rotation.y = PI/2
	check(kit.hinge.global_position.is_equal_approx(pivot) and
		kit.leaf.global_position.is_equal_approx(pivot+Vector3(0,1,-0.46)),"bad hinge")
	kit.hinge.rotation.y = 0


func photograph(kit: Kit, plan: Dictionary, light: String, scale: int) -> void:
	view.size = PHOTO*scale
	sun.light_energy = 1.05 if light == "day" else 0.48
	sun.light_color = Color("fff0d7" if light == "day" else "ffbb8c")
	ambient.ambient_light_color = Color("fff5ed" if light == "day" else "95afff")
	ambient.background_color = Color("28354a" if light == "day" else "161932")
	var actor := stamp("role.ranger.base","actor")
	var source := actor.texture.get_image()
	for index in 2:
		var end: Array = plan.ends[index]
		var cell := [5+end[3]-end[1],6+end[4]-end[2]]
		var corner := anchor(actor,cell,scale)
		var side := "street" if index == 0 else "inside"
		if index:
			# With the facade still in front the indoor actor must be occluded.
			var hidden := mismatch(await shot(),source,corner,scale)
			check(hidden > 0,"lost foreground depth")
		kit.cutaway(index == 1)
		var frame := await shot()
		if not index and scale == 1 and light == "day":
			var slot: int = fixture.plans.find(plan)
			sheet.blit_rect(frame, Rect2i(Vector2i.ZERO,PHOTO), Vector2i(slot%2,slot/2)*PHOTO)
		var lost := mismatch(frame,source,corner,scale)
		var path := "res://%s-%s-%dx-%s.png" % [plan.style,light,scale,side]
		check(frame.save_png(path) == OK,"capture failed")
		check(lost == 0, "%s lost %d" % [path,lost])
	kit.cutaway(false)
	actor.free()


func run() -> void:
	fixture = JSON.parse_string(FileAccess.get_file_as_string("res://scene.json"))
	root.add_child(view)
	view.own_world_3d = true
	view.add_child(camera)
	view.add_child(props)
	view.add_child(board)
	view.add_child(sun)
	sun.rotation_degrees = Vector3(-52,-32,0)
	ambient.background_mode = Environment.BG_COLOR
	ambient.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	ambient.ambient_light_energy = 0.55
	camera.environment = ambient
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = PHOTO.y/32.0
	var focus := PORTAL + Vector3(0,1.16,-1)
	camera.position = focus + (Vector3(1,0,1).normalized()*cos(ELEVATION) + Vector3.UP*sin(ELEVATION))*48
	camera.look_at(focus)
	camera.current = true
	for plan: Dictionary in fixture.plans:
		var kit := Kit.new()
		board.add_child(kit)
		kit.position = PORTAL
		kit.build(plan.style,plan.width,plan.depth)
		geometry(kit,plan)
		var ground := Node3D.new()
		kit.add_child(ground)
		for x in range(-4,5):
			for z in range(-5,4):
				var path := z == 3 or (x == 0 and z > 0)
				kit.block(ground, Vector3(x,-0.11,z),Vector3(1,0.18,1),"paving" if path else "grass")
		for light: String in ["day","dusk"]:
			for scale: int in [1,2]:
				await photograph(kit,plan,light,scale)
		kit.free()
	check(sheet.save_png("res://street.png") == OK,"sheet failed")
	print("A04-S01 observations complete")
	quit(1 if failed else 0)
