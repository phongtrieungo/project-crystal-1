# A02-S02 visual inspection. Positions are supplied by the native field replay.
extends SceneTree

const ROW := [2, 3, 0, 1] # NESW to atlas row
const NAMES := ["Warden","Spark","Ranger","Medic","Skiffhand","Lanternist"]
var directory: String
var textures := {}
var viewport := SubViewport.new()
var trial: Dictionary
var actors: Array[Sprite2D] = []
var runs := []
var samples := 0
var exposure := []
var sequence := []


func check(ok: bool, message: String) -> void:
	if not ok:
		push_error(message)
		quit(1)


func box(x: int, y: int, w: int, h: int, tint: String, depth := 0) -> void:
	var node := ColorRect.new()
	node.position = Vector2(x,y)
	node.size = Vector2(w,h)
	node.color = Color(tint)
	node.z_index = depth
	viewport.add_child(node)


func label(title: String, x: int, y: int, width: int, font_size := 14) -> void:
	var node := Label.new()
	node.text = title
	node.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	node.add_theme_font_size_override("font_size", font_size)
	node.add_theme_color_override("font_color", Color("ffedc6"))
	node.position = Vector2(x,y)
	node.size.x = width
	viewport.add_child(node)


func actor(key: String, point: Vector2, zoom := 1) -> Sprite2D:
	var node := Sprite2D.new()
	node.texture = textures["walk."+key]
	node.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	node.hframes = 8
	node.vframes = 4
	node.offset = Vector2(0,-24)
	node.scale = Vector2.ONE*zoom
	node.position = point
	viewport.add_child(node)
	return node


func clear() -> void:
	actors.clear()
	for child in viewport.get_children(): child.free()


func snap(name: String) -> Image:
	viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	var image := viewport.get_texture().get_image()
	if name: check(image.save_png(directory.path_join(name+".png")) == OK, "capture")
	return image


func parade() -> void:
	viewport.size = Vector2i(864,672)
	box(0,0,864,672,"102633")
	label("LANTERN FORD     /     FIELD MOVEMENT",0,12,864,20)
	var names := NAMES + NAMES + ["Keeper","Vendor","Villager"]
	for i in 15:
		var x := 96+(i%5)*168
		var y := 212+(i/5)*204
		box(x-80,y-164,160,166,"eac180" if i%2==0 else "a6c8ac")
		box(x-46,y-5,92,8,"937459" if i%2==0 else "698c7b")
		var tier := ".base" if i<6 else (".promoted" if i<12 else ".town")
		label(names[i]+("  +" if tier==".promoted" else ""),x-80,y+6,160)
		actors.append(actor(names[i].to_lower()+tier,Vector2(x,y),3))
	var tick := 0
	for row in 4:
		for column in [0,1,2,3,4,5,2,3,4,5,6]:
			for node in actors: node.frame_coords = Vector2i(column,row)
			await snap("cast-%02d" % tick)
			tick += 1
		for node in actors: node.frame_coords = Vector2i(7,(row+1)%4)
		await snap("cast-%02d" % tick)
		tick += 1
	clear()


func point(tile: Array, hall: bool) -> Vector2:
	if hall: return Vector2(320+(tile[0]-5)*40,286+(tile[1]-7)*30)
	return Vector2(144+(tile[0]-8)*40,108+(tile[1]-7)*30)


func scenery(order: Array, hall: bool) -> void:
	clear()
	viewport.size = Vector2i(640,384)
	box(0,0,640,384,"102633")
	label("KEEPER’S HALL" if hall else "LANTERN FORD    /    WEST LANE",0,6,640,17)
	for y in 11:
		for x in 16:
			var tint := ["aa6847","b37450"] if hall else ["eabd7f","edc487"]
			box(x*40,36+y*30,40,30,tint[(x+y)%2])
			box(x*40+(x+y)%4*6,41+y*30,5,2,"c48657")
	if not hall:
		box(0,36,640,50,"739653")
		box(50,47,188,42,"a65642")
		box(54,52,180,34,"e99656")
		box(124,46,40,43,"452d36")
		box(126,84,36,6,"ffdf78")
		for x in [69,191]:
			box(x,59,28,20,"6c3940")
			box(x+3,61,22,14,"ffe584")
		for i in 3: box(39+i*4,35+i*5,210-i*8,6,["214451","29706b","3c9690"][i])
		# A sign at y=266 covers the actor at y=258 but sits behind it at y=288.
		box(341,223,6,44,"663c3e",266*8)
		box(326,238,36,18,"452d36",266*8)
		box(328,240,32,14,"f08645",266*8)
		var vendor := actor("vendor.town",Vector2(504,168))
		vendor.z_index = 168*8
		var local := actor("villager.town",Vector2(64,234))
		local.z_index = 234*8
		local.frame_coords = Vector2i(0,3)
	else:
		box(0,35,640,58,"4c3240")
		box(300,302,40,30,"ffdf78")
		var keeper := actor("keeper.town",Vector2(320,166))
		keeper.z_index = 166*8
	for key in order:
		actors.append(actor(key,Vector2.ZERO))
	label("   •   ".join(order),0,367,640,11)


func column_at(first: int, length: int, ms: int) -> int:
	for col in range(first,first+length):
		if ms < exposure[col]: return col
		ms -= exposure[col]
	return first


func replay(order: Array, speed: int, capture: bool) -> void:
	var prior: Dictionary = trial.history[0]
	var hall := false
	var trace := []
	scenery(order,hall)
	for index in trial.history.size():
		var event: Dictionary = trial.history[index]
		var crossing: bool = event.zone != prior.zone
		if crossing:
			hall = event.zone == "hall"
			scenery(order,hall)
		var duration := 320
		if event.op == "stop": duration = 1600
		if event.op == "turn": duration = 240
		var count := duration/(40*speed)
		for step in range(1,count+1):
			var ms := (step-1)*40*speed
			for i in actors.size():
				var node := actors[i]
				var target := point(event.trail[i],hall)
				var start := target if crossing else point(prior.trail[i],hall)
				var fraction := float(step)/count
				var foot := start.lerp(target,fraction).round()
				var col := 0
				var facing := int(event.faces[i])
				if start != target:
					col = column_at(2,4,ms)
				elif event.op=="turn" and i==0:
					if ms<120: facing = (int(prior.faces[i])+1)%4
					col = column_at(6,2,ms%120)
				elif event.op=="stop":
					col = column_at(0,2,ms%1560)
				node.frame_coords = Vector2i(col,ROW[facing])
				node.position = foot
				node.z_index = int(foot.y)*8+4-i
				var bottom := node.to_global(node.get_rect().position+Vector2(16,48))
				check(bottom.distance_to(start.lerp(target,fraction))<=0.71,"foot drift")
				check(node.texture.resource_name=="walk."+order[i],"party order")
				samples += 1
			# Draw every sample, including the accelerated orders. Save one route.
			var image := await snap("step-%03d" % sequence.size() if capture else "")
			if capture: sequence.append([index,step])
			if step==count:
				if index in [3,4]:
					var sign := image.get_pixel(344,247)
					var covered := sign.r>0.89 and sign.g>0.45 and sign.g<0.6
					check(covered==(index==3),"sign sorting")
		var tiles := []
		var faces := []
		for i in actors.size():
			var node := actors[i]
			var tile := (node.position-point([0,0],hall))/Vector2(40,30)
			tiles.append([int(tile.x),int(tile.y)])
			faces.append(ROW.find(node.frame_coords.y))
			for j in i:
				var other := actors[j]
				check((node.z_index>other.z_index)==(node.position.y>other.position.y),"depth order")
		trace.append(["hall" if hall else "ford",tiles,faces])
		prior = event
	runs.append(trace)


func _initialize() -> void:
	directory = OS.get_cmdline_user_args()[0]
	trial = JSON.parse_string(FileAccess.get_file_as_string(directory.path_join("trial.json")))
	var pack: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(directory.path_join("walk.pack")))
	for frame: Dictionary in pack.manifest.assets[0].frames.slice(0,8):
		exposure.append(int(frame.ms))
	for key: String in pack.payloads:
		var img := Image.create_from_data(256,192,false,Image.FORMAT_RGBA8,Marshalls.base64_to_raw(pack.payloads[key]))
		var texture := ImageTexture.create_from_image(img)
		texture.resource_name = key
		textures[key] = texture
	call_deferred("run")


func run() -> void:
	root.add_child(viewport)
	await parade()
	for order in trial.orders:
		for speed in [1,2]:
			await replay(order,speed,runs.is_empty())
	var file := FileAccess.open(directory.path_join("runs.json"),FileAccess.WRITE)
	file.store_string(JSON.stringify(runs))
	file.close()
	print(runs.size()," replays, ",samples," anchor checks, ",sequence.size()," saved steps")
	quit()
