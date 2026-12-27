# A04-S01 · local origin is the center of the door cell. +Z faces the street.
extends Node3D

const ROOFS := {"house":"a74c37", "inn":"3e6884", "shop":"25817d", "castle":"484567"}
const SIGNS := {
	"house":["...y...", "..yyy..", ".yyyyy.", "yy...yy", ".y.y.y.", ".y...y.", ".yyyyy."],
	"shop":["..yyy..", ".y...y.", "yyyyyyy", "y.y.y.y", "y.y.y.y", ".yyyyy.", "......."],
	"inn":["..yyy..", ".yy....", "yy...y.", "yy..yyy", "yy...y.", ".yy...y", "..yyyy."],
	"castle":[".......", "y..y..y", "yy.y.yy", "yyyyyyy", ".yyyyy.", ".yyyyy.", "......."]
}
var kind: String
var shell := Node3D.new()
var rear := Node3D.new()
var hinge := Node3D.new()
var sill: MeshInstance3D
var leaf: MeshInstance3D
var paints := {}
var floor_tiles: Array[MeshInstance3D] = []


func pigment(key: String, x: int, y: int) -> Color:
	var grain := (x*43 + y*73 + x*y*11) % 107
	match key:
		"stone", "paving":
			var u := (x + 8*(y/8 % 2)) % 16
			var v := y % 8
			var base := Color("887d82" if key == "stone" else "c29e74")
			if u == 0 or v == 0: return base.darkened(0.38)
			if v == 1 or u == 1: return base.lightened(0.22)
			return base.darkened(0.09 if grain < 13 else 0.0)
		"timber", "door":
			if x % 8 == 0: return Color("392637")
			if x % 8 == 1: return Color("cb8051")
			if grain < 6: return Color("653238")
			return Color("804339" if key == "timber" else "a55937")
		"grass":
			return Color("aabb55" if grain < 5 else "799c4f" if grain < 16 else "88a950")
		"plaster":
			return Color("dfae7e" if grain < 7 else "f2cf9b")
		"tile":
			var u := (x + 4*(y/8 % 2)) % 8
			var v := (y + (1 if u < 2 or u > 6 else 0)) % 8
			var base: Color = Color(ROOFS[kind])
			if v == 0: return base.darkened(0.55)
			if v == 7: return base.lightened(0.24)
			if u == 0: return base.darkened(0.29)
			return base.lightened(0.08 if u < 3 else 0.0)
		"pane":
			if x < 4 or y < 4 or x > 27 or y > 27: return Color("402b37")
			if x in [15,16] or y in [12,13,23]: return Color("824136")
			return Color("ffed9d" if y < 17 else "ffad45")
		"crest":
			if x < 2 or y < 2 or x > 29 or y > 29: return Color("392637")
			if x < 5 or y < 5 or x > 26 or y > 26: return Color("e99b4f")
			if x < 26 and y < 26 and SIGNS[kind][(y-5)/3][(x-5)/3] == "y":
				return Color("fff0a3")
			return Color("233d52")
	return Color(key)


func paint(key: String) -> StandardMaterial3D:
	if not paints.has(key):
		var im := Image.create(32,32,false,Image.FORMAT_RGB8)
		for y in 32:
			for x in 32:
				im.set_pixel(x,y,pigment(key,x,y))
		var mat := StandardMaterial3D.new()
		# BoxMesh lays its six faces out on a 3 by 2 atlas.
		mat.uv1_scale = Vector3(3,2,1)
		mat.albedo_texture = ImageTexture.create_from_image(im)
		mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		mat.roughness = 1.0
		mat.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
		if key in ["pane","crest"]:
			mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		paints[key] = mat
	return paints[key]


func block(parent: Node3D, pos: Vector3, size: Vector3, key: String) -> MeshInstance3D:
	var shape := BoxMesh.new()
	shape.size = size
	shape.material = paint(key)
	var node := MeshInstance3D.new()
	node.mesh = shape
	node.position = pos
	parent.add_child(node)
	return node


func wall(parent: Node3D, center: Vector3, side: bool, window: bool) -> void:
	var panel := Node3D.new()
	parent.add_child(panel)
	panel.position = center
	if side: panel.rotation.y = PI/2
	block(panel, Vector3(0,0.3,0),Vector3(1,0.6,0.26),"stone")
	for level in 2:
		block(panel, Vector3(0,1.1+level,0),Vector3(1,1,0.24),"stone" if kind == "castle" else "plaster")
	block(panel, Vector3(-0.45,1.52,0),Vector3(0.1,2.2,0.32),"timber")
	for y in [0.65,2.47]:
		block(panel, Vector3(0,y,0.14),Vector3(1,0.13,0.1),"54303a")
	if window:
		block(panel,Vector3(0,1.58,0.15),Vector3(0.68,1.04,0.12),"pane")
		block(panel,Vector3(0,1,0.2),Vector3(0.82,0.12,0.28),"timber")


func tower(x: float) -> void:
	for level in 4:
		block(shell,Vector3(x,level+0.5,-0.55),Vector3(1.55,1,1.55),"stone")
	block(shell,Vector3(x,3.98,-0.55),Vector3(1.78,0.25,1.78),"493953")
	for dx in [-0.68,0.0,0.68]:
		for z in [-1.23,0.13]:
			block(shell,Vector3(x+dx,4.32,z),Vector3(0.41,0.55,0.41),"stone")
	for y in [1.45,2.98]:
		block(shell,Vector3(x,y,0.25),Vector3(0.32,0.8,0.08),"pane")
	block(shell,Vector3(x,5.0,-0.55),Vector3(0.08,2.1,0.08),"54303a")
	block(shell,Vector3(x+0.4,5.68,-0.55),Vector3(0.8,0.56,0.06),"b23746")
	block(shell,Vector3(x+0.4,5.48,-0.55),Vector3(0.81,0.1,0.07),"ffbd55")


func roof(radius: int, depth: int) -> void:
	var mid := -(depth-1)*0.5
	var run := depth*0.5
	var pitch := 0.64
	for sign_z in [-1,1]:
		for x in range(-radius,radius+1):
			for row in range(ceili(run)):
				var length := minf(1,run-row)
				var dist := row+length/2
				var pos := Vector3(x,2.68+(run-dist)*pitch,mid+sign_z*dist)
				var part := block(shell,pos,Vector3(1,0.2,length*sqrt(1+pitch*pitch)),"tile")
				part.rotation.x = sign_z*atan(pitch)
		# Fill the gable under the roof with stepped timber courses.
		for edge in [-radius,radius]:
			for row in range(int(run*8)):
				var dist := (row+0.5)/8
				var h := (run-dist)*pitch+0.08
				block(shell,Vector3(edge,2.60+h/2,mid+sign_z*dist),Vector3(0.26,h,0.125),"794237")
	for edge in [-radius,radius]:
		for slope in [-1,1]:
			var trim := block(shell, Vector3(edge+signi(edge)*0.48,2.66+run*pitch/2,mid+slope*run/2),
				Vector3(0.12,0.25,run*sqrt(1+pitch*pitch)),"452937")
			trim.rotation.x = slope*atan(pitch)
		block(shell,Vector3(edge+signi(edge)*0.18,2.8,mid),Vector3(0.12,0.2,depth),"452937")
		block(shell,Vector3(edge+signi(edge)*0.18,3.1,mid),Vector3(0.12,0.85,0.15),"452937")
	block(shell,Vector3(0,2.72+run*pitch,mid),Vector3(2*radius+1,0.2,0.32),"452937")


func build(style: String, width: int, depth: int) -> void:
	kind = style
	add_child(shell)
	add_child(rear)
	shell.add_child(hinge)
	var r := width/2
	for x in range(-r,r+1):
		for z in range(1-depth,1):
			if x or z:
				floor_tiles.append(block(self,Vector3(x,-0.06,z),Vector3(1,0.12,1),"timber"))
		if x:
			wall(shell,Vector3(x,0,0),false,abs(x) == r-1)
		wall(rear,Vector3(x,0,1-depth),false,false)
	for edge in [-r,r]:
		for z in range(2-depth,0):
			wall(rear if edge < 0 else shell,Vector3(edge,0,z),true,z == 2-depth)
		for end in [0,1-depth]:
			var parent := rear if end < 0 and edge < 0 else shell
			var offset := 0.25 if end < 0 else -0.25
			block(parent,Vector3(edge,1.3,end+offset),Vector3(0.44,2.6,0.54),"timber")
		if kind == "castle": tower(edge-signi(edge)*0.40)
	roof(r,depth)
	# Keep the one-cell threshold independent of the hinged leaf.
	sill = block(self,Vector3(0,-0.04,0),Vector3(1,0.08,1),"paving")
	floor_tiles.append(sill)
	hinge.position = Vector3(-0.46,0,0)
	leaf = block(hinge,Vector3(0.46,1,0),Vector3(0.92,2,0.12),"door")
	for y in [0.3,1.76]:
		block(hinge,Vector3(0.46,y,0.08),Vector3(0.92,0.1,0.06),"432938")
	block(hinge,Vector3(0.76,0.96,0.11),Vector3(0.13,0.13,0.13),"ffb747")
	for x in [-0.53,0.53]:
		block(shell,Vector3(x,1.07,0.1),Vector3(0.14,2.14,0.28),"472838")
	block(shell,Vector3(0,2.32,0),Vector3(1.22,0.52,0.4),"timber")
	# Keep the crest clear of the eaves and the approach silhouette.
	var sign_z := -2.2 if kind == "castle" else -1.0
	block(shell,Vector3(r+0.25,1.93,sign_z),Vector3(0.28,0.1,0.15),"54303a")
	var crest := block(shell,Vector3(r+0.36,1.56,sign_z),Vector3(1.2,1.2,0.12),"crest")
	crest.rotation.y = PI/2
	if kind == "shop":
		for i in range(-5,6):
			var awning := block(shell,Vector3(i*0.28,2.27,0.38),Vector3(0.28,0.10,0.58),
				"f8dfaa" if i%2 else "c24537")
			awning.rotation.x = 0.19
	if kind == "inn":
		block(shell,Vector3(-1.4,3.8,-1),Vector3(0.65,1.8,0.65),"stone")
		block(shell,Vector3(-1.4,4.7,-1),Vector3(0.81,0.22,0.81),"54303a")


func cutaway(inside: bool) -> void:
	shell.visible = not inside
