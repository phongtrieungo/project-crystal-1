# A05-S01 · reusable scenery on an unchanged field grid. +Z is south.
extends Node3D

const SIDES := [Vector2i.UP,Vector2i.RIGHT,Vector2i.DOWN,Vector2i.LEFT]
const RING := [Vector2(0,0),Vector2(1,0),Vector2(1,1),Vector2(0,1)]
var grid: Array
var outside: bool
var walls := {}
var floors := {}
var paints := {}
var arch := Node3D.new()
var mouth: Vector2i
var inside_corners := 0
var outside_corners := 0


func token(cell: Vector2i) -> String:
	if cell.y < 0 or cell.y >= grid.size() or cell.x < 0 or cell.x >= grid[0].length():
		return "#"
	return grid[cell.y][cell.x]


func stairs(row: int) -> bool:
	return not outside and row in [7,11]


func level(row: int) -> float:
	if outside: return 0.0
	return (0.5 if row < 11 else 0.0) + (0.5 if row < 7 else 0.0)


func height(z: float) -> float:
	var row := floori(z)
	if not stairs(row): return level(row)
	return level(row)+(3-floori((z-row)*4))*0.125


func material(key: String) -> StandardMaterial3D:
	if paints.has(key): return paints[key]
	var mat := StandardMaterial3D.new()
	mat.roughness = 1
	mat.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	if key == "basalt":
		mat.vertex_color_use_as_albedo = true
		mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	elif key in ["trail","steps","grass","water","slate"]:
		var base := Color({"trail":"bb9568","steps":"a8968d","grass":"749556",
			"water":"286987","slate":"50445e"}[key])
		var im := Image.create(32,32,false,Image.FORMAT_RGB8)
		for y in 32:
			for x in 32:
				var n := (x*137 + y*47 + x*y*11) % 151
				var c := base
				if n < 10: c = c.lightened(0.18)
				if n > 143: c = c.darkened(0.16)
				if key == "steps" and y < 5: c = Color("f7cf88")
				if key == "water" and (x+3*y)%23 < 2: c = Color("62cad0")
				if x == 0 or y == 0 or x == 31 or y == 31: c = base
				im.set_pixel(x,y,c)
		mat.albedo_texture = ImageTexture.create_from_image(im)
		mat.uv1_scale = Vector3(3,2,1)
		mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	else:
		mat.albedo_color = Color(key)
		if key in ["ffce68","6bede1"]:
			mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paints[key] = mat
	return mat


func block(parent: Node3D, at: Vector3, size: Vector3, key: String) -> MeshInstance3D:
	var box := BoxMesh.new()
	box.size = size
	box.material = material(key)
	var node := MeshInstance3D.new()
	node.mesh = box
	node.position = at
	parent.add_child(node)
	return node


func floor_tile(cell: Vector2i, mark: String) -> void:
	var pieces := []
	var key := "grass" if outside and mark == "," else "trail"
	if mark in ["#","T","~"]: key = "water" if mark == "~" else "slate"
	var count := 4 if stairs(cell.y) and mark == "." else 1
	for index in count:
		var z := cell.y+(index+0.5)/count
		var top := height(z)
		var at := Vector3(cell.x+0.5,(top-1)/2,z)
		pieces.append(block(self,at,Vector3(1,top+1,1.0/count),"steps" if count == 4 else key))
	floors[cell] = pieces


func facet(mesh: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, tint: Color) -> void:
	mesh.set_color(tint)
	mesh.add_vertex(a)
	mesh.add_vertex(b)
	mesh.add_vertex(c)


# Each corner consults two orthogonal neighbors and their shared diagonal.
# Exposed tips have a broad chamfer. Reentrant joins retain a narrow notch.
func contour(cell: Vector2i) -> PackedVector2Array:
	var points := PackedVector2Array()
	for i in 4:
		var a: Vector2i = SIDES[(i+3)%4]
		var b: Vector2i = SIDES[i]
		var left := token(cell+a) in ["#","T"]
		var right := token(cell+b) in ["#","T"]
		var bevel := 0.055
		if not left and not right:
			bevel = 0.25
			outside_corners += 1
		elif left and right and token(cell+a+b) not in ["#","T"]:
			bevel = 0.11
			inside_corners += 1
		points.append(RING[i]-Vector2(b)*bevel)
		points.append(RING[i]-Vector2(a)*bevel)
	return points


func crag(cell: Vector2i) -> void:
	var node := MeshInstance3D.new()
	add_child(node)
	node.position = Vector3(cell.x,level(cell.y),cell.y)
	walls[cell] = node
	var shape := contour(cell)
	var seed_value := (cell.x*73+cell.y*29+cell.x*cell.y*11)%37
	var h := 1.42+seed_value*0.023
	var mesh := SurfaceTool.new()
	mesh.begin(Mesh.PRIMITIVE_TRIANGLES)
	mesh.set_material(material("basalt"))
	var previous := PackedVector3Array()
	var colors := ["302b48","594769","74566b","473951","816079","bc897b","705577"]
	for k in 7:
		var ring := PackedVector3Array()
		for i in 8:
			var p := shape[i].lerp(Vector2(0.5,0.5),[0,0.03,0.15,0.04,0.07,0.26,0.4][k])
			var y: float = [-0.05,0.27,0.33,0.37,0.77,0.94,1.0][k]*h
			ring.append(Vector3(p.x,y+((i+seed_value)%3-1)*0.045,p.y))
		if k > 0:
			for i in 8:
				var j := (i+1)%8
				var tint := Color(colors[k-1]).darkened(((i+seed_value)%5)*0.045)
				facet(mesh,previous[i],ring[i],ring[j],tint)
				facet(mesh,previous[i],ring[j],previous[j],tint.lightened(0.04))
		previous = ring
	for i in 8:
		facet(mesh,previous[i],Vector3(0.5,h,0.5),previous[(i+1)%8],Color(colors[6]))
	mesh.generate_normals()
	node.mesh = mesh.commit()


func portal() -> void:
	add_child(arch)
	arch.position = Vector3(mouth.x+0.5,level(mouth.y),mouth.y+0.5)
	for side in [-1,1]:
		for i in 4:
			block(arch,Vector3(side*(1.12-i*0.06),0.35+i*0.63,0),
				Vector3(0.68,0.64,0.94),"705777" if i%2 else "856375")
		block(arch,Vector3(side*0.95,1.4,0.5),Vector3(0.18,0.64,0.16),"ffce68")
	block(arch,Vector3(0,2.85,0),Vector3(2.45,0.48,1),"ac806f")
	block(arch,Vector3(0,2.64,0.54),Vector3(0.43,0.76,0.26),"6bede1")
	block(arch,Vector3(0,1.22,-0.34),Vector3(1.7,2.5,0.12),"151329")
	for i in 3:
		block(self,arch.position+Vector3(0,0.015,(i-1)*0.26),Vector3(0.9-i*0.18,0.025,0.1),"ffce68")


func build(rows: Array, entry: Vector2i, wood: bool) -> void:
	grid = rows
	outside = wood
	mouth = entry
	for y in grid.size():
		for x in grid[y].length():
			var cell := Vector2i(x,y)
			var mark := token(cell)
			floor_tile(cell,mark)
			if mark in ["#","T"]: crag(cell)
			if mark in ["C","L","D"] and cell != mouth:
				block(self,Vector3(x+0.5,height(y+0.5)+0.23,y+0.5),Vector3(0.5,0.46,0.5),"6bede1")
	portal()


func reveal(foot: Vector3, enabled: bool) -> void:
	for cell: Vector2i in walls:
		var dx := cell.x+0.5-foot.x
		var dz := cell.y+0.5-foot.z
		var covers := dx+dz >= 0 and dx+dz <= 6 and absf(dx-dz) <= 2
		walls[cell].scale.y = 0.055 if enabled and covers else 1.0
	arch.visible = outside or not enabled
