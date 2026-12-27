# A05-S02 · Stonework and paired appearances for a read-only room snapshot.
extends Node3D

const GOLD := "e4a355"
const INK := "27213f"
const JADE := "58fadd"
const PAIRS := {
	"left":["raised","pressed"], "right":["raised","pressed"],
	"gate":["barred","clear"], "chest":["latched","empty"], "altar":["dormant","lit"]
}
var paints := {}
var stone: String
var edge: String
var ruin: bool


func group(parent: Node3D, key: String, at: Vector3) -> Node3D:
	var node := Node3D.new()
	node.name = key
	node.position = at
	parent.add_child(node)
	return node


func brick(parent: Node3D, at: Vector3, size: Vector3, tint: String) -> MeshInstance3D:
	if not paints.has(tint):
		var paint := StandardMaterial3D.new()
		paint.roughness = 1.0
		paint.albedo_color = Color(tint)
		if tint in [stone,edge,"767c76","697477","768282","625079","594b70","615379"]:
			var tile := Image.create(32,32,false,Image.FORMAT_RGB8)
			for y in 32:
				for x in 32:
					var n := (x*137+y*49+x*y*13)%157
					var v := 0.76 if n < 9 else (0.89 if n < 28 else 1.0)
					if y == 31 or x == 31: v = 0.68
					tile.set_pixel(x,y,Color(v,v,v))
			paint.albedo_texture = ImageTexture.create_from_image(tile)
			paint.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		if tint in [JADE,"ffdb77"]:
			paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		paints[tint] = paint
	var piece := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	piece.mesh = box
	piece.material_override = paints[tint]
	piece.position = at
	parent.add_child(piece)
	return piece


func pillar(x: float, z: float, courses: int) -> void:
	var root := group(self,"pier",Vector3(x,0,z))
	brick(root,Vector3(0,0.13,0),Vector3(1.08,0.26,1.08),edge)
	brick(root,Vector3(0,0.33,0),Vector3(0.9,0.14,0.9),GOLD)
	for i in courses:
		brick(root,Vector3(0,0.61+i*0.42,0),Vector3(0.76,0.42,0.76),stone)
	var top := 0.4+courses*0.42
	brick(root,Vector3(0,top,0),Vector3(0.94,0.12,0.94),edge)
	if ruin:
		for i in 4:
			brick(root,Vector3(i*0.17-0.27,top-i*0.06,0.38),Vector3(0.18,0.18+i*0.16,0.25),"76944c")
	else:
		brick(root,Vector3(0,top+0.15,0),Vector3(1.1,0.19,1.1),GOLD)
		brick(root,Vector3(0,top/2,0.39),Vector3(0.14,top-0.8,0.04),INK)


func masonry() -> void:
	brick(self,Vector3(0,-0.4,0),Vector3(10.1,0.7,10.1),INK)
	var tiles := ["767c76","697477","768282"] if ruin else ["625079","594b70","615379"]
	for x in range(-5,5):
		for z in range(-5,5):
			var index := posmod(17*x+z*7+x*z,3)
			brick(self,Vector3(x+0.5,-0.06,z+0.5),Vector3(0.985,0.12,0.985),tiles[index])
	for i in 10:
		for side in 2:
			if side == 1 and i == 0: continue
			if side == 0 and i in [4,5]: continue
			var count := 2+(i*7+side*3)%4 if ruin else 5
			for j in count:
				var at := Vector3(i-4.5,j*0.45+0.225,-4.65)
				if side == 1: at = Vector3(-4.65,at.y,i-4.5)
				brick(self,at,Vector3(1,0.45,1),edge if j == count-1 else stone)
	for x in [-1.5,1.5]: pillar(x,-4.06,6)
	pillar(-4.04,-1.5,3 if ruin else 5)
	pillar(-4.04,3.5,1 if ruin else 5)
	if ruin:
		for i in 30:
			var at := Vector3(-3.8+(i*7%11)*0.14,0.08,-3.8+(i*13%31)*0.26)
			brick(self,at,Vector3(0.28,0.16,0.26),stone if i%3 else "859953").rotation.y = i*0.7
	else:
		brick(self,Vector3(0,0.012,0),Vector3(2.1,0.024,10),"9e3452")
		for x in [-0.94,0.94]:
			brick(self,Vector3(x,0.033,0),Vector3(0.08,0.02,10),GOLD)
		for z in [-3,2,4]:
			brick(self,Vector3(0,0.04,z),Vector3(0.54,0.02,0.54),GOLD).rotation.y = PI/4


func sconce(x: float, z: float) -> void:
	var root := group(self,"lamp",Vector3(x,0,z))
	for i in 3:
		var w := 0.72 if i != 1 else 0.39
		brick(root,Vector3(0,0.19+0.36*i,0),Vector3(w,0.36,w),INK if i != 2 else GOLD)
	for i in 3:
		var fire := brick(root,Vector3((i-1)*0.14,1.26,0),Vector3(0.18,0.64 if i == 1 else 0.35,0.2),"ffdb77")
		fire.rotation.z = (1-i)*0.34
	var light := OmniLight3D.new()
	root.add_child(light)
	light.position = Vector3(0,1.66,0)
	light.light_color = Color("ff9948")
	light.light_energy = 3.2
	light.omni_range = 3.9


func gateway() -> void:
	var root := group(self,"gate",Vector3(0,0,-4.06))
	brick(root,Vector3(0,3.37,0),Vector3(4.1,0.42,1),stone)
	brick(root,Vector3(0,3.62,0),Vector3(4.32,0.13,1.1),edge)
	for state: String in PAIRS.gate:
		var open := state == "clear"
		var frame := group(root,state,Vector3.ZERO)
		var h := 0.42 if open else 3.05
		for i in range(-2,3):
			brick(frame,Vector3(i*0.38,3.12-h/2,0),Vector3(0.15,h,0.2),INK)
			brick(frame,Vector3(i*0.38,3.12-h,0),Vector3(0.17,0.17,0.22),GOLD)
		brick(frame,Vector3(0,3.28,0.55),Vector3(0.48,0.48,0.2),JADE if open else GOLD).rotation.z = PI/4
		if not open:
			for y in [0.7,1.9]:
				brick(frame,Vector3(0,y,0.1),Vector3(2,0.18,0.18),GOLD)


func coffer() -> void:
	var root := group(self,"chest",Vector3(2.95,0,1.4))
	brick(root,Vector3(0,0.38,0),Vector3(1.54,0.74,1.04),"a03a36")
	brick(root,Vector3(0,0.76,0),Vector3(1.62,0.1,1.11),GOLD)
	brick(root,Vector3(0,0.82,0),Vector3(1.34,0.04,0.88),INK)
	for x in [-0.58,0.58]:
		brick(root,Vector3(x,0.4,0),Vector3(0.14,0.78,1.1),GOLD)
	for key: String in PAIRS.chest:
		var lid := group(root,key,Vector3(0,0.85,-0.54))
		brick(lid,Vector3(0,0.17,0.54),Vector3(1.59,0.34,1.08),"d95438")
		for x in [-0.58,0.58]:
			brick(lid,Vector3(x,0.19,0.54),Vector3(0.16,0.39,1.12),GOLD)
		brick(lid,Vector3(0,0,1.12),Vector3(0.32,0.39,0.1),"ffdb77")
		if key == "empty": lid.rotation.x = -PI/2


func build(broken: bool) -> void:
	ruin = broken
	stone = "808980" if ruin else "e2caad"
	edge = "515e62" if ruin else "775477"
	masonry()
	gateway()
	coffer()
	sconce(-2.73,-2.85)
	sconce(3.55,-2.85)
	if not ruin:
		for z in [-2.91,1.08]:
			for i in 5:
				brick(self,Vector3(-4.1,1.58,z+i*0.2),Vector3(0.09,1.39-abs(i-2)*0.17,0.21),"9e3452")
			brick(self,Vector3(-4.03,1.65,z+0.4),Vector3(0.09,0.44,0.44),GOLD).rotation.x = PI/4
	for key: String in ["left","right"]:
		var pad := group(self,key,Vector3(-2 if key == "left" else 2,0,3.48))
		brick(pad,Vector3(0,0.11,0),Vector3(1.3,0.22,1.3),INK)
		for pose: String in PAIRS.left:
			var down := pose == "pressed"
			var plate := group(pad,pose,Vector3(0,0.23 if down else 0.58,0))
			brick(plate,Vector3(0,-0.17,0),Vector3(1.08,0.41,1.08),stone)
			brick(plate,Vector3(0,0.06,0),Vector3(0.71,0.08,0.71),JADE if down else GOLD).rotation.y = PI/4
	var base := group(self,"altar",Vector3(0,0,-0.65))
	for i in 4:
		var w := [2.4,1.92,1.42,1.96][i] as float
		brick(base,Vector3(0,0.2+i*0.36,0),Vector3(w,0.36,w),stone if i%2 == 0 else edge)
	for pose: String in PAIRS.altar:
		var active := pose == "lit"
		var gem := group(base,pose,Vector3(0,2.42 if active else 1.57,0))
		for i in 2:
			var facet := MeshInstance3D.new()
			var cut := CylinderMesh.new()
			cut.radial_segments = 6
			cut.top_radius = 0
			cut.bottom_radius = 0.49 if active else 0.32
			cut.height = 0.74 if active else 0.34
			facet.mesh = cut
			facet.position.y = cut.height*0.5 if i == 0 else -cut.height*0.5
			facet.rotation.x = 0 if i == 0 else PI
			var crystal := StandardMaterial3D.new()
			crystal.albedo_color = Color("40e4d4" if active else GOLD)
			crystal.emission_enabled = active
			crystal.emission = Color("09545e")
			facet.material_override = crystal
			gem.add_child(facet)
		if active:
			for i in 8:
				brick(gem,Vector3(cos(i*PI/4),-0.49,sin(i*PI/4)),Vector3(0.12,0.36,0.12),"ffdb77")


func present(left: bool, right: bool, unlocked: bool, opened: bool, lit: bool) -> void:
	var states := {"left":left,"right":right,"gate":unlocked,"chest":opened,"altar":lit}
	for key: String in states:
		for i in 2:
			get_node(key+"/"+PAIRS[key][i]).visible = i == int(states[key])
