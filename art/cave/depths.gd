# A05-S03 · presentation only. Native '~' tiles stay solid in both treatments.
extends "res://echo.gd"

const Kit := preload("res://sanctuary.gd")
const GLYPHS := {
	"danger":["0001000","0011100","0010100","0110110","0100010","1101011","1111111"],
	"water":["0000000","0100010","1010101","0001000","0100010","1010101","0001000"],
	"exit":["0011110","0010010","0001010","1111110","0001010","0010010","0011110"],
	"mirror":["0001000","0010100","0100010","1001001","0100010","0010100","0001000"],
	"contact":["1100011","0110110","0011100","0001000","0011100","0100010","1000001"]
}
var marks := {}
var mirrors := {}
var lamps := Node3D.new()
var glow := Node3D.new()
var sparks := Node3D.new()
var trim := Node3D.new()
var ruin := false


func ink(key: String) -> StandardMaterial3D:
	var paint := material(key)
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return paint


func basin(hot: bool) -> StandardMaterial3D:
	var key := "magma" if hot else "spring"
	if paints.has(key): return paints[key]
	var colors := ["592339","ac3433","f35a28","ffbe48"] if hot else ["12274d","144067","197291","68cee0"]
	var tile := Image.create(32,32,false,Image.FORMAT_RGB8)
	for y in 32:
		for x in 32:
			var wave := roundi(2*sin(x*PI/8.0))
			var stripe := posmod(y+wave,8)
			var band := 3 if stripe == 0 and x%16 < 10 else (2 if stripe < 3 else 1)
			if hot:
				var flow := 0.48*sin((x-2*y)*PI/16.0)+0.24*cos((x+y)*PI/4.0)
				var crack := absf(sin((2*x+y)*PI/16.0)+cos((2*y-x)*PI/16.0)+flow)
				band = 3 if crack < 0.21 else (2 if crack < 0.52 else (1 if crack < 1 else 0))
			tile.set_pixel(x,y,Color(colors[band]))
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.albedo_texture = ImageTexture.create_from_image(tile)
	paint.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	paints[key] = paint
	return paint


func lamp(parent: Node3D, at: Vector3, hue: String) -> void:
	var light := OmniLight3D.new()
	parent.add_child(light)
	light.position = at
	light.light_color = Color(hue)
	light.omni_range = 4.8
	light.light_energy = 3.6


func mark(cell: Vector2i, kind: String) -> void:
	var tile := Image.create(11,11,false,Image.FORMAT_RGB8)
	tile.fill(Color("100f23"))
	for y in 7:
		for x in 7:
			if GLYPHS[kind][y][x] == "1": tile.set_pixel(x+2,y+2,Color("fff8d7"))
	var sign_node := Sprite3D.new()
	sign_node.texture = ImageTexture.create_from_image(tile)
	sign_node.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sign_node.pixel_size = 1.0/32
	sign_node.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	sign_node.position = Vector3(cell.x+0.5,0.62,cell.y+0.5)
	add_child(sign_node)
	marks[cell] = sign_node


func bank() -> void:
	ink("fff3b4")
	ink("141226")
	for z in range(6,11):
		for x in [7,16]:
			block(trim,Vector3(x,0.05,z+0.5),Vector3(0.24,0.1,1),"141226")
			for k in 3:
				var dash := block(trim,Vector3(x,0.115,z+0.17+k/3.0),Vector3(0.18,0.04,0.18),"fff3b4")
				dash.rotation.y = PI/4 if z < 9 else 0.0
	mark(Vector2i(7,8),"danger")
	mark(Vector2i(7,9),"water")
	for x in [8,11,14]:
		lamp(glow,Vector3(x,1,7.5),"ff5421")
		lamp(glow,Vector3(x,0.6,10),"2e9cff")
	for i in 26:
		var pos := Vector3(7.25+(i*17%26)*0.25,0.3,6.25+i%5*0.55)
		block(sparks,pos,Vector3.ONE*0.07,"ffce68")


func dress(rows: Array, vault: bool) -> void:
	grid = rows
	ruin = vault
	outside = true # Use the flat variant of the A05-S01 floor.
	for node in [arch,lamps,glow,sparks,trim]: add_child(node)
	var kit := Kit.new()
	add_child(kit)
	kit.ruin = true
	kit.stone = "808980"
	kit.edge = "515e62"
	for z in grid.size():
		for x in grid[z].length():
			var cell := Vector2i(x,z)
			var symbol := token(cell)
			floor_tile(cell,symbol)
			match symbol:
				"#":
					if vault:
						kit.pillar(x+0.5,z+0.5,2+(x+z)%3)
						walls[cell] = kit.get_child(-1)
					else: crag(cell)
				"~": floors[cell][0].material_override = basin(z < 9)
				"M":
					var base := Vector3(x+0.5,0,z+0.5)
					block(self,base+Vector3.UP*0.23,Vector3(0.69,0.46,0.69),"785776")
					mirrors[cell] = block(self,base+Vector3.UP*0.6,Vector3(0.48,0.21,0.48),"ffce68")
					mark(cell,"mirror")
					lamp(lamps,base+Vector3.UP*1.6,"ffac52")
				"D","!":
					mark(cell,"exit" if symbol == "D" else "contact")
					for i in 3:
						block(self,Vector3(x+0.5,0.06,z+0.2+i*0.3),Vector3(0.9-0.2*i,0.09,0.14),"ffce68")
					lamp(lamps,Vector3(x+0.5,1.6,z+0.5),"ffbb62")
	if not vault:
		bank()
	else:
		for z in range(3,12):
			for x in range(6,9):
				if token(Vector2i(x,z)) != ".": continue
				var at := Vector3(x+0.5,0.012,z+0.5)
				block(self,at,Vector3(0.99,0.024,0.99),"7b3853" if x == 7 else "544260")
				if x != 7:
					block(self,at+Vector3.UP*0.02,Vector3(0.09,0.025,1),"d39157")
				elif z%2 == 0:
					block(self,at+Vector3.UP*0.02,Vector3(0.42,0.025,0.42),"d39157").rotation.y = PI/4


func apply_view(mode: String, flags: int, tick: int, fault: bool) -> void:
	lamps.visible = mode != "low"
	glow.visible = mode in ["day","dim"]
	sparks.visible = glow.visible
	trim.visible = not fault
	for i in (sparks.get_child_count() if sparks.visible else 0):
		sparks.get_child(i).position.y = 0.22+posmod(i*13+tick,23)*0.054
	for cell: Vector2i in mirrors:
		var set_bit := (flags & (4 if cell.x == 3 else 8)) != 0
		mirrors[cell].position.y = 0.39 if set_bit else 0.6
		mirrors[cell].material_override = material("6bede1" if set_bit else "ffce68")
