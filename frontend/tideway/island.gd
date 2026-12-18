extends "res://main.gd"

var island: Node3D
var waves: Node3D
var view_key := ""
var clock_time := 0.0
var marker: MeshInstance3D


func build_stage() -> void:
	build_lighting_and_cameras()
	world_env.environment.glow_enabled = false
	world_env.environment.ambient_light_energy = 0.72
	world_env.environment.fog_density = 0.007
	sun_light.rotation_degrees = Vector3(-55, -28, 0)
	sun_light.light_color = Color("ffe5bb")
	town_camera.size = 17.2
	town_camera.position = Vector3(8, 10, 15)
	town_camera.look_at(Vector3(2, 0.3, -1))
	waves = Node3D.new()
	add_child(waves)
	add_box(self, Vector3(0,-1.15,0), Vector3(80,0.4,80), Color("167b8d"))
	for i in range(210):
		var x := float((i * 73) % 239) / 9 - 11
		var z := float((i * 43) % 197) / 10 - 11
		add_box(waves, Vector3(x,-0.93,z), Vector3(0.18 + (i % 6)*0.12,0.025,0.065),
			Color("67d3cc") if i % 4 == 0 else Color("299eaf"))


func animate_water(delta: float) -> void:
	clock_time += delta
	waves.position.x = sin(clock_time * 0.65) * 0.42
	if is_instance_valid(marker): marker.position.y = 1.85 + sin(clock_time * 3) * 0.08


func block(x: float, y: float, z: float, w: float, h: float, d: float, color: String, glow := false) -> MeshInstance3D:
	return add_box(island, Vector3(x,y,z), Vector3(w,h,d), Color(color), glow)


func pine(x: float, z: float, height: float, autumn: bool) -> void:
	block(x,0.42,z,0.25,0.94,0.25,"603d32")
	for i in range(3):
		var crown := CylinderMesh.new()
		crown.radial_segments = 7
		crown.top_radius = 0.04
		crown.bottom_radius = (0.8 - i * 0.15) * height
		crown.height = 1.15 * height
		var mesh := MeshInstance3D.new()
		mesh.mesh = crown
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color((["a54530","e87832","ffbb52"] if autumn else ["114e4a","187261","48a472"])[i])
		mesh.material_override = mat
		island.add_child(mesh)
		mesh.position = Vector3(x, (1.0 + i * 0.47)*height, z)


func cottage(x: float, z: float, roof: String) -> void:
	block(x,0.88,z,2.6,1.75,2,"ffdc9b")
	for dx: float in [-1.24, 1.24]:
		block(x+dx,0.9,z+1,0.14,1.8,0.14,"543332")
	block(x,0.63,z+1,0.67,1.26,0.12,"573733")
	for dx: float in [-0.8,0.8]:
		block(x+dx,1.0,z+1,0.52,0.66,0.16,"603427")
		block(x+dx,1.0,z+1.1,0.4,0.53,0.06,"ffd65b",true)
		block(x+dx,1.0,z+1.14,0.05,0.55,0.04,"87472e")
	for i in range(6):
		block(x,1.72+i*0.18,z,3.05,0.23,2.66-i*0.43,roof if i % 2 == 0 else "9e4537")
	block(x-0.94,2.58,z,0.39,1.3,0.45,"705257")
	block(x,2.83,z,3.18,0.14,0.26,"f2954c")


func ship(x: float, z: float) -> void:
	for i in range(3):
		block(x,-0.87+i*0.19,z,3.8+i*0.36,0.22,1.2+i*0.23,"75402e" if i < 2 else "d98d48")
	for side: int in [-1,1]:
		block(x+side*2.12,-0.24,z,0.53,0.36,1.33,"8c4830")
		block(x+side*2.34,-0.04,z,0.28,0.26,0.96,"edb65d")
		block(x,-0.29,z+side*0.77,4.24,0.2,0.15,"824031")
	for plank in range(9):
		block(x-1.82+plank*0.45,-0.34,z,0.41,0.11,1.28,"d99150")
	block(x-0.6,1,z-0.46,0.13,3.35,0.13,"532f24")
	for i in range(9):
		block(x-0.5+i*0.08,0.55+i*0.21,z-0.53,1.75-i*0.16,0.22,0.09,"fff3ce" if i != 4 else "d94a36")
	block(x-1.05,2.57,z-0.5,0.87,0.36,0.09,"de4738")


func traveler(x: float, z: float, cloak: String, hair: String) -> void:
	var pixels: Array[String] = [
		".....####.......","...##hhhh##.....","..#hhhhhllh#....","..#hhhlllhhh#...",
		".#hhhhlhhhhhh#..",".#hhhffhhfffh#..","..#hf#fff#ff#...","..#hf#fff#ff#...",
		"...#fffsfff#....","..##ggggggg##...",".#ccggtgggccc#..","#cccctttcccccc#.",
		"#cc#ctttccc#cc#.","#ff#bbbbbbb#ff#.",".##ccggggccc##..","..#ccddddccc#...",
		"..#cc#dd#ccc#...","...##b##bb##....","...#bb##bbb#....","...###..###....."]
	var tex := make_pixel_texture(pixels, {"#":Color("242036"),"h":Color(hair),"l":Color("ffcd81"),
		"f":Color("ffd29a"),"s":Color("ac5948"),"c":Color(cloak),"g":Color("efb844"),
		"t":Color("fff0ce"),"b":Color("6b3727"),"d":Color("302e49")})
	var sprite := add_billboard(island,Vector3(x,0.84,z),tex,0.082)
	sprite.shaded = false
	add_shadow_disc(island,Vector3(x,0.12,z),0.47)


func show_place(place: int, fighting: bool, ended: bool, actor: int) -> void:
	var key := "%d-%s-%s-%d" % [place,fighting,ended,actor if fighting else -1]
	if key == view_key: return
	view_key = key
	if island:
		remove_child(island)
		island.queue_free()
	island = Node3D.new()
	add_child(island)
	lantern_lights.clear()
	var dungeon := place in [3,8,11,14]
	var top := "597086" if dungeon else ("c5a558" if place in [6,7,12] else "70ae56")
	if place == 5:
		ship(0,0)
	else:
		for x in range(-5,5):
			for z in range(-4,4):
				if abs(x+0.5)+abs(z+0.5) > 7: continue
				var y := -0.66 - 0.1 * ((x*x+z*z)%4)
				block(x+0.5,y,z+0.5,1,1.15,1,"594657" if dungeon else "925a42")
				block(x+0.5,-0.14,z+0.5,1.002,0.32,1.002,top)
				if (z == 1 or (x == 0 and z < 2)) and not dungeon:
					block(x+0.5,0.045,z+0.5,0.99,0.06,0.97,"deb875")
				elif (x*x+z*7)%3 == 0:
					block(x+0.4,0.05,z+0.35,0.38,0.06,0.14,"8497a6" if dungeon else "a8ca60")
					if not dungeon: block(x+0.23,0.12,z+0.46,0.12,0.2,0.12,"ffde78")
		if place in [1,4,7,10]:
			cottage(-1.55,-1.8,"c95136" if place != 10 else "437095")
			if place in [7,10]: cottage(1.8,-2.35,"a14132")
			else: pine(2.5,-2.4,1.25,false)
		if dungeon or place in [13,15]:
			var tint: String = {3:"ad89ff",8:"ff8336",11:"60ddff",13:"57ffd1",14:"ff749b",15:"9bf5ff"}[place]
			if ended: tint = "ffd058"
			if place in [3,8,11]:
				for side: int in [-1,1]:
					for i in range(4):
						var h := 0.8 + 0.6 * (i % 3)
						block(side*(3.6-i*0.33),h/2,-0.45-i*0.82,1.15,h,1.32,"434161")
						block(side*(3.6-i*0.33),h+0.35,-0.45-i*0.82,0.19,0.88,0.32,tint,true).rotation_degrees.z = side * 17
			if place == 14:
				for side: int in [-1,1]:
					block(side*2,2.31,-2,0.87,1.64,0.16,"9e2948")
					block(side*2,2.1,-1.88,0.38,0.38,0.12,"ffcb63").rotation_degrees.z = 45
			for x: int in [-3,-1,1,3]:
				var h := 3.1 if abs(x) == 1 else 1.8
				block(x,h/2,-2,0.64,h,0.8,"474264")
				block(x,h,-2,0.91,0.3,1,"a39088")
				block(x,h+0.29,-2,0.5,0.42,0.5,tint,true)
			block(0,3.22,-2,2.8,0.48,0.87,"584f72")
			block(0,1.48,-2.3,1.6,2.96,0.25,"202038")
			block(0,1.65,-2,0.76,0.76,0.76,tint,true).rotation_degrees.z = 45
			if ended:
				block(0,3.4,-2,0.56,4.4,0.56,"ffe491",true)
				for i in range(25):
					block((i*7%19)*0.44-4,0.5+(i*13%20)*0.23,-1.2,0.09,0.11,0.09,"ffd957",true)
		else:
			pine(-4.1,-0.75,1.12,place in [1,6,7])
			pine(3.6,0.07,0.87,true)
			if place in [2,6,9,12]:
				for i in range(5): pine(i*1.43-3,-2.25,0.9+0.15*(i%3),place==6)
				if place != 2: ship(0,5.55)
		if place in [1,4]:
			for i in range(7): block(0.5,0.04,4.1+i*0.37,1.8,0.11,0.33,"ba7844")
			if place == 4: ship(-2.85,5.45)
		add_lantern(island,Vector3(-3,0,2.15))
		add_lantern(island,Vector3(3.3,0,2.15))
	if fighting:
		traveler(-3.1,0.3,"c34431","924124")
		traveler(-0.85,1.6,"357dc4","693650")
		marker = block(-3.1 if actor == 0 else -0.85,1.85,0.3 if actor == 0 else 1.6,0.23,0.23,0.23,"ffcf58",true)
		marker.rotation_degrees.z = 45
		add_billboard(island,Vector3(2.1,1.1,0.75),make_enemy_texture(1),0.18)
		add_shadow_disc(island,Vector3(2.1,0.12,0.75),0.75)
		block(0.55,0.2,-0.45,0.75,0.32,0.66,"323046")
	elif place != 5:
		traveler(-1.75,1.3,"c34431","924124")
		traveler(-0.53,1.4,"357dc4","693650")
		traveler(0.7,1.42,"309071","4e3140")
		traveler(1.94,1.48,"9963be","c9753b")
