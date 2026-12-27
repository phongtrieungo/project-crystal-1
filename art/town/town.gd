# A04-S03 · presentation only. Coordinates are scenery anchors for PH2-P04/P06 places.
extends Node3D

const Kit := preload("res://exteriors.gd")
const Room := preload("res://interiors.gd")
const STOPS := {
	1: Vector2i(1,6), 2: Vector2i(6,6), 3: Vector2i(5,4),
	4: Vector2i(6,10), 5: Vector2i(10,10), 6: Vector2i(13,10),
	7: Vector2i(16,10), 8: Vector2i(10,8), 9: Vector2i(16,16)
}
const TREES := [[1,2,"alder"],[0,4,"fir"],[3,3,"copper"],[8,2,"fir"],
	[14,3,"alder"],[20,3,"copper"],[21,5,"fir"],[2,9,"alder"],[1,10,"fir"],
	[20,8,"alder"],[21,10,"copper"],[2,16,"fir"],[4,16,"alder"],[20,16,"fir"]]
var yard := Kit.new()
var room := Room.new()
var camera := Camera3D.new()
var sun := DirectionalLight3D.new()
var sky := Environment.new()
var gate := Node3D.new()
var hero: Sprite3D
var river := ShaderMaterial.new()
var trees: Array[Sprite3D] = []
var lanterns: Array[OmniLight3D] = []
var bushes: Array[Sprite3D] = []
var cache := {}
var dark := false


func center(tile: Vector2i) -> Vector3:
	return Vector3(tile.x+0.5,0,tile.y+0.5)


func texture(key: String, w: int, h: int) -> ImageTexture:
	if not cache.has(key):
		var data := FileAccess.get_file_as_bytes("res://"+key+".rgba")
		var image := Image.create_from_data(w,h,false,Image.FORMAT_RGBA8,data)
		cache[key] = ImageTexture.create_from_image(image)
	return cache[key]


func billboard(node: Sprite3D, tile: Vector2i, height: int) -> void:
	node.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	node.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	node.pixel_size = 1.0/32
	node.offset.y = height/2.0
	node.position = center(tile) + camera.global_basis.z*0.06
	node.render_priority = tile.x+tile.y


func actor(parent: Node3D, name_key: String, tile: Vector2i) -> Sprite3D:
	var node := Sprite3D.new()
	parent.add_child(node)
	node.texture = texture(name_key,256,192)
	node.hframes = 8
	node.vframes = 4
	billboard(node,tile,48)
	return node


func lamp(x: int, z: int) -> void:
	var base := center(Vector2i(x,z))
	yard.block(yard,base+Vector3.UP*0.85,Vector3(0.16,1.7,0.16),"54303a")
	yard.block(yard,base+Vector3.UP*1.8,Vector3(0.39,0.56,0.39),"pane")
	yard.block(yard,base+Vector3.UP*2.11,Vector3(0.54,0.15,0.54),"843e32")
	var halo := OmniLight3D.new()
	yard.add_child(halo)
	halo.position = base+Vector3.UP*1.67
	halo.light_color = Color("ffac54")
	halo.omni_range = 3.5
	halo.light_energy = 2.2
	lanterns.append(halo)


func waterway() -> void:
	var shader := Shader.new()
	shader.code = FileAccess.get_file_as_string("res://water.gdshader")
	river.shader = shader
	river.set_shader_parameter("currents",texture("currents",32,32))
	river.set_shader_parameter("reflections",true)
	var plane := PlaneMesh.new()
	plane.size = Vector2(22,3)
	plane.material = river
	var water := MeshInstance3D.new()
	water.mesh = plane
	water.position = Vector3(11,-0.12,13.5)
	yard.add_child(water)
	for z in range(12,15):
		for i in 4:
			yard.block(yard,Vector3(16.5,-0.06,z+0.125+i*0.25),Vector3(2.6,0.12,0.215),"bc7347" if i%2 else "995336")
		for x in [15.32,17.68]:
			yard.block(yard,Vector3(x,0.15,z+0.5),Vector3(0.18,0.8,0.18),"timber")
			yard.block(yard,Vector3(x,0.46,z+0.5),Vector3(0.12,0.1,1),"f4b753")
	yard.add_child(gate)
	gate.position = Vector3(16.5,0,11.92)
	var rail := yard.block(gate,Vector3(0,0.54,0),Vector3(2.5,0.44,0.16),"aa2638")
	rail.mesh.material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	for x in [-0.8,0.0,0.8]:
		var bar := yard.block(gate,Vector3(x,0.54,0.1),Vector3(0.24,0.5,0.05),"ffe18c")
		bar.rotation.z = -0.4


func build() -> void:
	add_child(camera)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.current = true
	camera.environment = sky
	sky.background_mode = Environment.BG_COLOR
	sky.background_color = Color("10192b")
	sky.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	add_child(sun)
	sun.rotation_degrees = Vector3(-52,-32,0)
	add_child(yard)
	yard.kind = "house"
	yard.add_child(yard.rear)
	yard.add_child(yard.shell)
	yard.shell.add_child(yard.hinge)
	add_child(room)
	room.compose("west",JSON.parse_string(FileAccess.get_file_as_string("res://room.json")),
		["west",5,8,5,7])
	frame_room(false)
	for z in 18:
		if z in [12,13,14]: continue
		for x in 22:
			var road := (z == 6 and x <= 11) or (x == 6 and z in [7,8,9]) or (z == 10 and x in range(6,17))
			road = road or (x == 10 and z in [8,9]) or (x == 16 and z >= 11) or (x == 11 and z == 5)
			yard.block(yard,center(Vector2i(x,z))+Vector3.DOWN*0.14,Vector3(1,0.26,1),
				"paving" if road else "grass")
	for info in [["inn",5],["house",11],["shop",17]]:
		var home := Kit.new()
		yard.add_child(home)
		home.position = center(Vector2i(info[1],4))
		home.build(info[0],5,4)
	for x in range(22):
		if x in [15,16,17]: continue
		var base := center(Vector2i(x,11))
		yard.block(yard,base+Vector3.UP*0.2,Vector3(0.12,0.4,0.12),"timber")
		yard.block(yard,base+Vector3.UP*0.31,Vector3(1,0.09,0.08),"854732")
	for tile in [[3,5],[8,5],[13,5],[18,6],[4,10],[15,8],[18,11],[14,16],[19,16]]:
		lamp(tile[0],tile[1])
	# A lookout standard, capped posts and planted riverbanks.
	yard.block(yard,Vector3(15.5,1.16,7.5),Vector3(0.14,2.32,0.14),"timber")
	yard.block(yard,Vector3(15.5,2.32,7.5),Vector3(0.26,0.26,0.26),"ffcf69")
	yard.block(yard,Vector3(15.98,1.78,7.5),Vector3(0.94,0.8,0.09),"b33848")
	yard.block(yard,Vector3(15.98,1.51,7.5),Vector3(0.96,0.1,0.1),"f8bb5b")
	for spec in TREES:
		var tree := Sprite3D.new()
		yard.add_child(tree)
		billboard(tree,Vector2i(spec[0],spec[1]),80)
		trees.append(tree)
	for tile in [[0,8],[2,8],[4,9],[3,9],[8,8],[9,8],[13,7],[14,6],[16,5],
			[19,6],[20,10],[2,15],[5,16],[7,15],[9,16],[11,15],[19,15],[21,16]]:
		var bush := Sprite3D.new()
		yard.add_child(bush)
		billboard(bush,Vector2i(tile[0],tile[1]),24)
		bushes.append(bush)
	waterway()
	actor(yard,"keeper",Vector2i(6,5))
	actor(room,"vendor",room.npc)
	hero = actor(self,"warden",STOPS[1])
	# The two hosts stand behind the leader at their conversation anchors.
	hero.render_priority = 48
	lighting(false)


func frame_room(inside: bool) -> void:
	room.visible = inside
	yard.visible = not inside
	camera.size = 11.25 if inside else 22.5
	var focus := Vector3(5.5,1,4.5) if inside else Vector3(11,1.2,9)
	var angle := deg_to_rad(40.0)
	camera.position = focus+(Vector3(1,0,1).normalized()*cos(angle)+Vector3.UP*sin(angle))*48
	camera.look_at(focus)


func lighting(night: bool) -> void:
	dark = night
	sun.light_color = Color("809bdd" if night else "ffe6ba")
	sun.light_energy = 0.4 if night else 1.0
	sky.ambient_light_color = Color("93a3ec" if night else "ffefde")
	sky.ambient_light_energy = 0.46 if night else 0.57
	for halo in lanterns: halo.visible = night
	for i in trees.size():
		trees[i].texture = texture("tree."+TREES[i][2]+(".night" if night else ".day"),64,80)
	for i in bushes.size():
		var variety: String = ["berry","juniper","rust"][i%3]
		bushes[i].texture = texture("bush."+variety+(".night" if night else ".day"),32,24)
	var delta := Image.create(704,96,false,Image.FORMAT_RGBA8)
	delta.fill(Color("224264" if night else "26859b"))
	for y in [0,93]:
		delta.fill_rect(Rect2i(0,y,704,3),Color("49728780" if night else "75c9bf80"))
	river.set_shader_parameter("delta_map",ImageTexture.create_from_image(delta))
	river.set_shader_parameter("reduced",night)
