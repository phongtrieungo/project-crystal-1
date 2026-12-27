# CH01-04 · Dress one field map. Read-only over the grid, links and flags.
# Nothing here moves the party, opens a passage or writes a save.
extends Node3D

const WORLD = preload("res://field_maps.gd").DATA
const ART = preload("res://field_terrain.gd").DATA
const House := preload("res://field_house.gd")
const Room := preload("res://field_room.gd")
const Cave := preload("res://depths.gd")
const Coffer := preload("res://sanctuary.gd")
const NEEDS := {"open": 0, "pass": 1, "mirrors": 12, "victory": 16, "restored": 32}
const SIDES := [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT]
const WALK := [".", ",", "=", "!"]
const COS := 0.7660444
const SIN := 0.6427876
const ROOT2 := 1.4142136
# Door cell, module, width, depth, roof and crest.
const HOMES := {
	"hall": ["house", 7, 5, "shop", "castle"], "shop": ["shop", 7, 4, "castle", "shop"],
	"inn": ["inn", 5, 4, "inn", "inn"], "west": ["house", 5, 4, "house", "house"],
	"east": ["house", 5, 4, "house", "house"]}
const LAMPS := [[17, 5], [12, 3], [21, 16], [6, 16], [29, 14], [27, 5]]

var key: String
var grid: Array
var flags := 0
var clock := 0.0
var cutaway := true
var restored := false
var facing := Basis()
var solids := {}
var targets := {}
var occluders: Array[Dictionary] = []
var gates: Array[Dictionary] = []
var by_flag: Array[Dictionary] = []
var flora: Array[StandardMaterial3D] = []
var glows: Array[OmniLight3D] = []
var paints := {}
var kit := House.new()
var cave: Cave
var river: ShaderMaterial
var ground: StandardMaterial3D
var torch: OmniLight3D
var beam: Node3D
var lamp: Array = []


# Only the upper gallery is raised. Its two stair rows climb north.
static func height(map: String, z: float) -> float:
	if map != "upper": return 0.0
	var row := floori(z)
	var base := (0.5 if row < 11 else 0.0) + (0.5 if row < 7 else 0.0)
	if row in [7, 11]: base += (3 - floori((z - row) * 4)) * 0.125
	return base


# The camera climbs evenly while the feet take each tread.
static func ramp(map: String, z: float) -> float:
	if map != "upper": return 0.0
	return 0.5 * clampf(12.0 - z, 0, 1) + 0.5 * clampf(8.0 - z, 0, 1)


func token(cell: Vector2i) -> String:
	var x := clampi(cell.x, 0, grid[0].length() - 1)
	var y := clampi(cell.y, 0, grid.size() - 1)
	var mark: String = grid[y][x]
	return "." if mark == "D" and Vector2i(x, y) != cell else mark


func walkable(cell: Vector2i) -> bool:
	if cell.x < 0 or cell.y < 0 or cell.y >= grid.size() or cell.x >= grid[0].length(): return false
	return grid[cell.y][cell.x] in WALK


func middle(cell: Vector2i) -> Vector3:
	return Vector3(cell.x + 0.5, height(key, cell.y + 0.5), cell.y + 0.5)


# Does a box over one cell cover a camera-facing silhouette standing at this foot?
static func covers(cell: Vector2i, base: float, top: float, foot: Vector3,
		pull := 2.0, half := 0.625, tall := 1.875) -> bool:
	var u := (foot.x - foot.z) / ROOT2
	if (cell.x + 1 - cell.y) / ROOT2 <= u - half or (cell.x - cell.y - 1) / ROOT2 >= u + half: return false
	var v := foot.y * COS - (foot.x + foot.z) / ROOT2 * SIN
	if top * COS - (cell.x + cell.y) / ROOT2 * SIN <= v: return false
	var near := (cell.x + cell.y + 2) / ROOT2
	if base * COS - near * SIN >= v + tall: return false
	# Compare depths along the same view ray, on the front face or else the top face.
	var lip := top * COS - near * SIN
	var depth := (near + minf(v + tall, lip) * SIN) / COS
	if lip < v: depth = (top * COS - v) / SIN * COS + top * SIN
	return depth > (foot.x + foot.z) / ROOT2 * COS + foot.y * SIN + pull


func block(at: Vector3, size: Vector3, tint: String, parent: Node3D = kit) -> MeshInstance3D:
	return kit.block(parent, at, size, tint)


func glow(at: Vector3, tint: String, reach: float, power: float, parent: Node3D = self) -> OmniLight3D:
	var light := OmniLight3D.new()
	parent.add_child(light)
	light.position = at
	light.light_color = Color(tint)
	light.omni_range = reach
	light.light_energy = power
	return light


func group(id: String, at: Vector3, parent: Node3D = kit) -> Node3D:
	var node := Node3D.new()
	node.name = id
	parent.add_child(node)
	node.position = at
	return node


func dress(map: String, basis_now: Basis, state: int) -> void:
	key = map
	facing = basis_now
	grid = WORLD.maps[map].grid
	kit.kind = "house"
	kit.shared = paints
	add_child(kit)
	for node in [kit.shell, kit.rear]: kit.add_child(node)
	kit.shell.add_child(kit.hinge)
	for y in grid.size():
		for x in grid[y].length():
			var cell := Vector2i(x, y)
			if not walkable(cell): solids[cell] = grid[y][x]
	if ART.layout.has(map): outdoors()
	elif map in ["upper", "lower", "vault"]: underground()
	else: indoors()
	passages()
	present(state)


# Terrain, water and planting for the village, forest and road.
func outdoors() -> void:
	var built := {}
	if key == "ford": built = village()
	terrain(built)
	if key == "wood": forest_marks()
	if key == "road": signpost(Vector2i(12, 4))
	plant(built)


func atlas(set_name: String) -> ImageTexture:
	var raw := Marshalls.base64_to_raw(ART[set_name]).decompress(
		int(ART.count) * 4096, FileAccess.COMPRESSION_DEFLATE)
	var rows: Array = ART.layout[key]
	var sheet := Image.create_from_data(32, 32 * int(ART.count), false, Image.FORMAT_RGBA8, raw)
	var image := Image.create(rows[0].size() * 32, rows.size() * 32, false, Image.FORMAT_RGBA8)
	for y in rows.size():
		for x in rows[y].size():
			image.blit_rect(sheet, Rect2i(0, int(rows[y][x]) * 32, 32, 32), Vector2i(x, y) * 32)
	return ImageTexture.create_from_image(image)


func terrain(built: Dictionary) -> void:
	var rows: Array = ART.layout[key]
	var pad := int(ART.pad)
	var span := Vector2(rows[0].size(), rows.size())
	ground = StandardMaterial3D.new()
	ground.roughness = 1
	ground.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	ground.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	var chunks := {}
	for y in rows.size():
		for x in rows[y].size():
			var cell := Vector2i(x - pad, y - pad)
			var mark := token(cell)
			if built.has(cell) or mark in ["~", "="] or (mark == "L" and beside(cell, "=")): continue
			var part := Vector2i(x / 6, y / 6)
			if not chunks.has(part):
				chunks[part] = SurfaceTool.new()
				chunks[part].begin(Mesh.PRIMITIVE_TRIANGLES)
				chunks[part].set_material(ground)
				chunks[part].set_normal(Vector3.UP)
			for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
				chunks[part].set_uv((Vector2(x, y) + corner) / span)
				chunks[part].add_vertex(Vector3(cell.x + corner.x, 0, cell.y + corner.y))
			for side: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN]:
				if token(cell + side) in ["~", "="]:
					var out := Vector3(side.x, 0, side.y) * 0.47
					block(middle(cell) + out + Vector3.DOWN * 0.16,
						Vector3(0.06 if side.x else 1.0, 0.3, 0.06 if side.y else 1.0), "8a6044")
	for part: Vector2i in chunks:
		var node := MeshInstance3D.new()
		node.mesh = chunks[part].commit()
		add_child(node)
	river = ShaderMaterial.new()
	river.shader = preload("res://water.gdshader")
	var ripples := Marshalls.base64_to_raw(ART.currents)
	river.set_shader_parameter("currents", ImageTexture.create_from_image(
		Image.create_from_data(32, 32, false, Image.FORMAT_RGBA8, ripples)))
	river.set_shader_parameter("reflections", true)
	var plane := PlaneMesh.new()
	plane.size = span
	plane.material = river
	var water := MeshInstance3D.new()
	water.mesh = plane
	water.position = Vector3(span.x / 2 - pad, -0.17, span.y / 2 - pad)
	add_child(water)
	for y in grid.size():
		for x in grid[y].length():
			if grid[y][x] == "=": planks(Vector2i(x, y))


func beside(cell: Vector2i, mark: String) -> bool:
	return SIDES.any(func(side: Vector2i) -> bool: return token(cell + side) == mark)


func planks(cell: Vector2i) -> void:
	var at := middle(cell)
	for i in 4:
		block(at + Vector3(0, -0.05, i * 0.25 - 0.375), Vector3(1, 0.1, 0.225), "bc7347" if i % 2 else "995336")
	for side: Vector2i in SIDES:
		if token(cell + side) != "~": continue
		var edge := Vector3(side.x, 0, side.y) * 0.45
		block(at + edge + Vector3.UP * 0.1, Vector3(0.11, 0.55, 0.11), "54303a")
		block(at + edge + Vector3.UP * 0.02, Vector3(0.07 if side.x else 1.0, 0.09, 0.07 if side.y else 1.0), "f4b753")


# Seeded choice per solid socket. Foreground sockets fall back to low foliage.
func plant(built: Dictionary) -> void:
	var stock := {}
	var pad := int(ART.pad)
	for y in range(-pad, grid.size() + pad):
		for x in range(-pad, grid[0].length() + pad):
			var cell := Vector2i(x, y)
			if token(cell) != "T" or built.has(cell): continue
			var seed_value := ("grove/1/%s/%d/%d" % [key, x, y]).sha256_buffer()
			var sort := "tree" if seed_value[1] % 5 else "bush"
			if key == "ford" and [x, y] in LAMPS:
				post(cell)
				continue
			if sort == "tree" and shades(cell, 0.95, 2.35): sort = "bush"
			if sort == "bush" and shades(cell, 0.45, 0.7): sort = "fern"
			if sort == "fern":
				hedge(cell)
				continue
			var id: String = ART.grove[sort][seed_value[0] % 3]
			if not stock.has(id): stock[id] = []
			stock[id].append(middle(cell))
	for id: String in stock:
		scatter(id, stock[id])


func shades(cell: Vector2i, half: float, tall: float) -> bool:
	for dy in range(-6, 1):
		for dx in range(-6, 1):
			var near := cell + Vector2i(dx, dy)
			if near == cell or absf(dx - dy) / ROOT2 >= half + 0.45: continue
			var mark := "" if near.x < 0 or near.y < 0 or near.x >= grid[0].length() or near.y >= grid.size() else str(grid[near.y][near.x])
			var over := tall + (dx + dy) / ROOT2 * SIN
			# Party billboards may stand in front of low leaves. Landmarks may not lose their base.
			if mark in WALK and over > 0.32: return true
			if mark in ["D", "L", "C", "S"] and over > 0.05: return true
	return false


func scatter(id: String, places: Array) -> void:
	var item: Dictionary = ART.sprites[id]
	var size := Vector2(item.size[0], item.size[1])
	var pixels := Marshalls.base64_to_raw(item.rgba).decompress(int(size.x * size.y) * 4, FileAccess.COMPRESSION_DEFLATE)
	var paint := StandardMaterial3D.new()
	paint.albedo_texture = ImageTexture.create_from_image(
		Image.create_from_data(int(size.x), int(size.y), false, Image.FORMAT_RGBA8, pixels))
	paint.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flora.append(paint)
	var quad := QuadMesh.new()
	quad.size = size / 32
	quad.center_offset = Vector3(0, size.y / 64, 0)
	quad.material = paint
	var many := MultiMesh.new()
	many.transform_format = MultiMesh.TRANSFORM_3D
	many.mesh = quad
	many.instance_count = places.size()
	for i in places.size():
		many.set_instance_transform(i, Transform3D(facing, places[i] + facing.z * 0.06))
	var node := MultiMeshInstance3D.new()
	node.name = id.replace(".", "_")
	node.multimesh = many
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)


func hedge(cell: Vector2i) -> void:
	var at := middle(cell)
	block(at + Vector3.UP * 0.12, Vector3(0.98, 0.24, 0.98), "2f6b46")
	for i in 5:
		var spot := at + Vector3((i * 7 % 5) * 0.2 - 0.4, 0.27, (i * 3 % 5) * 0.2 - 0.4)
		block(spot, Vector3(0.22, 0.1, 0.2), "6fa04c" if i % 2 else "498556")


func post(cell: Vector2i) -> void:
	var at := middle(cell)
	block(at + Vector3.UP * 0.4, Vector3(0.14, 0.8, 0.14), "54303a")
	block(at + Vector3.UP * 0.94, Vector3(0.32, 0.4, 0.32), "pane")
	block(at + Vector3.UP * 1.19, Vector3(0.44, 0.1, 0.44), "843e32")
	glows.append(glow(at + Vector3.UP * 1.3, "ffac54", 3.6, 1.8))


func village() -> Dictionary:
	var built := {}
	for id: String in HOMES:
		var plan: Array = HOMES[id]
		var end: Array = WORLD.links[id].ends[0]
		var door := Vector2i(end[1], end[2])
		var home := House.new()
		home.shared = paints
		home.roof_skin = plan[3]
		home.crest_skin = plan[4]
		add_child(home)
		home.position = middle(door)
		home.raise(plan[0], plan[1], plan[2])
		home.name = "home_" + id
		var boxes: Array = []
		var r: int = plan[1] / 2
		for x in range(-r, r + 1):
			for z in range(1 - int(plan[2]), 1):
				var cell := door + Vector2i(x, z)
				built[cell] = true
				boxes.append([cell, 0.0, home.peak(x, z, plan[2])])
		occluders.append({"boxes": boxes, "cut": home.cut, "node": null, "on": false})
		targets[door] = [home.sill, home.leaf]
		glows.append(glow(home.position + Vector3(0, 1.5, 1.1), "ffb45e", 3.2, 1.3))
	tower(Vector2i(15, 9))
	ferry(Vector2i(15, 19))
	return built


# The dark beacon shows a hollow lamp. The restored one adds light, not just hue.
func tower(cell: Vector2i) -> void:
	var at := middle(cell)
	var base := group("beacon", at)
	block(Vector3(0, 0.2, 0), Vector3(0.98, 0.4, 0.98), "stone", base)
	block(Vector3(0, 0.55, 0), Vector3(0.8, 0.3, 0.8), "stone", base)
	targets[cell] = [base.get_child(0), base.get_child(1)]
	var upper := group("shaft", Vector3.ZERO, base)
	for i in 4:
		block(Vector3(0, 1.0 + i * 0.6, 0), Vector3(0.62, 0.6, 0.62), "stone", upper)
	block(Vector3(0, 3.2, 0), Vector3(1.0, 0.16, 1.0), "timber", upper)
	for x: float in [-0.36, 0.36]:
		for z: float in [-0.36, 0.36]:
			block(Vector3(x, 3.68, z), Vector3(0.1, 0.8, 0.1), "54303a", upper)
	block(Vector3(0, 4.14, 0), Vector3(1.06, 0.14, 1.06), "25817d", upper)
	block(Vector3(0, 4.32, 0), Vector3(0.6, 0.24, 0.6), "25817d", upper)
	var dark := group("dark", Vector3.ZERO, upper)
	block(Vector3(0, 3.42, 0), Vector3(0.34, 0.24, 0.34), "26304d", dark)
	var lit := group("lit", Vector3.ZERO, upper)
	block(Vector3(0, 3.68, 0), Vector3(0.52, 0.72, 0.52), "pane", lit)
	by_flag.append({"bit": 32, "off": dark, "on": lit})
	lamp = [dark, lit]
	beam = group("beam", Vector3.UP * 3.68, upper)
	var ray := MeshInstance3D.new()
	var cone := CylinderMesh.new()
	cone.bottom_radius = 0.16
	cone.top_radius = 1.0
	cone.height = 13
	cone.radial_segments = 12
	cone.cap_top = false
	cone.cap_bottom = false
	var haze := StandardMaterial3D.new()
	haze.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	haze.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	haze.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	haze.albedo_color = Color(1, 0.82, 0.42, 0.07)
	cone.material = haze
	ray.mesh = cone
	ray.position = Vector3(0, 0, 6.6)
	ray.rotation.x = PI / 2
	ray.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	beam.add_child(ray)
	glow(Vector3(0, 0.2, 0), "ffd489", 11, 1.3, beam)
	by_flag.append({"bit": 32, "off": null, "on": beam})
	occluders.append({"boxes": [[cell, 0.7, 4.5]], "cut": func(away: bool) -> void: upper.visible = not away,
		"node": null, "on": false})


# The opening shows the beacon before it fails. No flag changes.
func show_beacon(on: bool) -> void:
	if lamp.is_empty(): return
	lamp[0].visible = not on
	lamp[1].visible = on
	beam.visible = on


func ferry(cell: Vector2i) -> void:
	var at := middle(cell)
	var pole := group("mooring", at)
	block(Vector3(0, 0.45, 0), Vector3(0.2, 1.2, 0.2), "54303a", pole)
	block(Vector3(0, 1.0, 0), Vector3(0.72, 0.1, 0.16), "timber", pole)
	block(Vector3(0, 0.78, 0), Vector3(0.28, 0.3, 0.28), "ffb747", pole)
	targets[cell] = pole.get_children()
	# Before the beacon returns, the last ferry waits dark, short of the pier.
	var adrift := boat(Vector3(11.5, 0, 21.2), false)
	var docked := boat(Vector3(15.5, 0, 21.3), true)
	by_flag.append({"bit": 32, "off": adrift, "on": docked})


func boat(at: Vector3, home: bool) -> Node3D:
	var hull := group("ferry_docked" if home else "ferry_adrift", at)
	for i in 3:
		block(Vector3(0, -0.1 + i * 0.16, 0), Vector3(3.2 + i * 0.3, 0.17, 1.1 + i * 0.16), "timber" if i < 2 else "bc7347", hull)
	for side: float in [-1, 1]:
		block(Vector3(side * 1.95, 0.42, 0), Vector3(0.3, 0.3, 1.1), "54303a", hull)
	block(Vector3(-0.5, 0.75, 0), Vector3(1.3, 0.7, 0.9), "plaster", hull)
	block(Vector3(-0.5, 1.16, 0), Vector3(1.5, 0.14, 1.1), "a74c37", hull)
	block(Vector3(-0.5, 0.78, 0.47), Vector3(0.5, 0.34, 0.05), "pane" if home else "26304d", hull)
	block(Vector3(1.2, 0.95, 0), Vector3(0.1, 1.2, 0.1), "54303a", hull)
	block(Vector3(1.2, 1.55, 0), Vector3(0.24, 0.26, 0.24), "pane", hull)
	glow(Vector3(1.2, 1.5, 0), "ffac54", 3.4, 1.6, hull)
	return hull


func forest_marks() -> void:
	for cell: Vector2i in solids:
		match solids[cell]:
			"C": trunk(cell)
			"L": flood_post(cell) if cell == Vector2i(6, 6) else signpost(cell)
	# A05-S01 crags and arch frame the cave mouth.
	cave = Cave.new()
	add_child(cave)
	cave.grid = grid
	cave.outside = true
	cave.mouth = Vector2i(19, 0)
	for y in range(-3, 1):
		for x in range(15, 24):
			var cell := Vector2i(x, y)
			if cell == cave.mouth: continue
			cave.crag(cell)
			cave.walls[cell].scale.y = 1.25 if y == 0 else 1.7
	cave.portal()
	house_cave()
	targets[cave.mouth] = [cave.arch]


func trunk(cell: Vector2i) -> void:
	var unit := group("cache", middle(cell))
	block(Vector3(0, 0.3, 0), Vector3(0.87, 0.6, 0.72), "door", unit)
	for y: float in [0.12, 0.47]:
		block(Vector3(0, y, 0), Vector3(0.91, 0.08, 0.76), "54303a", unit)
	block(Vector3(0, 0.39, 0.4), Vector3(0.15, 0.21, 0.06), "ffbf52", unit)
	targets[cell] = unit.get_children()


func flood_post(cell: Vector2i) -> void:
	var unit := group("flood_mark", middle(cell))
	block(Vector3(0, 0.55, 0), Vector3(0.26, 1.1, 0.26), "timber", unit)
	for i in 3:
		block(Vector3(0, 0.3 + i * 0.3, 0), Vector3(0.32, 0.1, 0.32), "68c5d4" if i < 2 else "fff0cf", unit)
	block(Vector3(0, 1.14, 0), Vector3(0.38, 0.12, 0.38), "54303a", unit)
	targets[cell] = unit.get_children()


func signpost(cell: Vector2i) -> void:
	var unit := group("sign", middle(cell))
	block(Vector3(0, 0.65, 0), Vector3(0.15, 1.3, 0.15), "54303a", unit)
	for i in 2:
		var arm := block(Vector3(0.1 - i * 0.2, 1.12 - i * 0.32, 0.1), Vector3(0.86, 0.24, 0.09), "bc7347", unit)
		arm.rotation.y = 0.5 - i * 0.7
		block(Vector3(0.1 - i * 0.2, 1.12 - i * 0.32, 0.16), Vector3(0.4, 0.05, 0.05), "fff0cf", unit).rotation.y = arm.rotation.y
	targets[cell] = unit.get_children()


func indoors() -> void:
	var room := Room.new()
	room.shared = paints
	add_child(room)
	var end: Array = WORLD.links[key].ends[1]
	room.furnish_map(key, WORLD.maps[key], end)
	targets[Vector2i(end[1], end[2])] = [room.sill]
	for cell: Vector2i in room.modules:
		if room.modules[cell].get_meta("prop") == "shelf":
			occluders.append({"boxes": [[cell, 0.0, 1.95]], "cut": Callable(), "node": room.modules[cell], "on": false})
	for x: float in [1.7, 9.3]:
		glows.append(glow(Vector3(x, 1.9, 1.5), "ffb45e", 4.5, 1.1))


# Parent every optional group so an unused one is freed with the map.
func house_cave() -> void:
	for node in [cave.arch, cave.lamps, cave.glow, cave.sparks, cave.trim]:
		if not node.get_parent(): cave.add_child(node)


func underground() -> void:
	cave = Cave.new()
	add_child(cave)
	if key == "upper":
		var plain: Array = []
		for row: String in grid:
			plain.append(row.replace("C", ".").replace("L", ".").replace("D", "."))
		cave.build(plain, Vector2i(11, 16), false)
		cave.arch.hide()
		house_cave()
		for cell: Vector2i in solids:
			match solids[cell]:
				"~": cave.floors[cell][0].material_override = cave.basin(false)
				"D":
					cave.mark(cell, "exit")
					cave.marks[cell].position.y += height(key, cell.y + 0.5)
					cave.lamp(cave.lamps, middle(cell) + Vector3.UP * 1.6, "ffbb62")
				"C": coffer(cell)
				"L": reflection(cell)
	else:
		cave.dress(grid, key == "vault")
		# Keep the highest ember behind a party member on the bank.
		cave.sparks.scale.y = 0.85
		if key == "lower": etchings()
		else: warning_ring(Vector2i(7, 4))
	for cell: Vector2i in cave.marks:
		targets[cell] = [cave.marks[cell]]
	for cell: Vector2i in cave.mirrors:
		cave.marks[cell].position.y = 1.12
		targets[cell] = [cave.mirrors[cell], cave.marks[cell]]
	for cell: Vector2i in cave.walls:
		var wall: Node3D = cave.walls[cell]
		var base := height(key, cell.y + 0.5)
		var top := base + (2.4 if key != "vault" else 2.1)
		# A landmark behind this rock keeps it low for the whole visit.
		var low := false
		for spot: Vector2i in targets:
			if spot != cell and covers(cell, base, top, middle(spot), 0.0, 0.42, 0.95): low = true
		occluders.append({"boxes": [[cell, base, top]], "cut": Callable(), "node": wall, "on": low, "low": low,
			"stub": 0.42 if key == "upper" and cell.y in [7, 11] else 0.13})
	torch = glow(Vector3.ZERO, "ffa45c", 5.5, 2.4)


func coffer(cell: Vector2i) -> void:
	var box := Coffer.new()
	add_child(box)
	box.stone = "808980"
	box.edge = "515e62"
	box.coffer()
	var chest: Node3D = box.get_node("chest")
	chest.position = middle(cell)
	chest.scale = Vector3.ONE * 0.58
	chest.rotation.y = PI / 2
	# FLD1 holds no chest record, so the lid stays latched.
	chest.get_node("empty").hide()
	targets[cell] = [chest]


func reflection(cell: Vector2i) -> void:
	var unit := group("reflection", middle(cell))
	block(Vector3(0, 0.12, 0), Vector3(0.9, 0.24, 0.9), "stone", unit)
	block(Vector3(0, 0.27, 0), Vector3(0.7, 0.06, 0.7), "68c5d4", unit)
	block(Vector3(0, 0.62, 0), Vector3(0.24, 0.62, 0.24), "pane", unit).rotation.y = PI / 4
	targets[cell] = unit.get_children()
	glow(middle(cell) + Vector3.UP * 0.9, "8fe9e2", 5, 2.2)


# One inlaid line per mirror, from its pedestal to the north seal.
func etchings() -> void:
	for info in [[4, 4, [Vector2(3.5, 5.6), Vector2(3.5, 4.5), Vector2(4.5, 4.5), Vector2(4.5, 3.4), Vector2(11.35, 3.4), Vector2(11.35, 1.1)]],
			[8, 18, [Vector2(19.5, 5.6), Vector2(19.5, 4.5), Vector2(18.5, 4.5), Vector2(18.5, 3.6), Vector2(11.65, 3.6), Vector2(11.65, 1.1)]]]:
		var pair: Array = []
		for lit in 2:
			var line := group("etched_%d_%d" % [info[0], lit], Vector3.ZERO, self)
			var points: Array = info[2]
			for i in points.size() - 1:
				var a: Vector2 = points[i]
				var b: Vector2 = points[i + 1]
				var c := (a + b) / 2
				var d := (b - a).abs()
				var strip := kit.block(line, Vector3(c.x, 0.012, c.y), Vector3(d.x + 0.12, 0.02, d.y + 0.12), "6bede1" if lit else "5b4a66")
				if lit: strip.material_override = cave.ink("6bede1")
			pair.append(line)
		by_flag.append({"bit": info[0], "off": pair[0], "on": pair[1]})


func warning_ring(cell: Vector2i) -> void:
	var ring := MeshInstance3D.new()
	var shape := TorusMesh.new()
	shape.inner_radius = 2.05
	shape.outer_radius = 2.2
	shape.rings = 48
	shape.ring_segments = 4
	ring.mesh = shape
	ring.scale.y = 0.12
	ring.material_override = cave.ink("d39157")
	ring.position = middle(cell) + Vector3.UP * 0.035
	add_child(ring)
	cave.marks[cell].position.y = 1.75
	by_flag.append({"bit": 16, "off": ring, "on": null})
	by_flag.append({"bit": 16, "off": cave.marks[cell], "on": null})


# Every gated threshold is barred on both sides until its own requirement is met.
func passages() -> void:
	for link: Dictionary in WORLD.links.values():
		for end: Array in link.ends:
			if end[0] != key: continue
			var cell := Vector2i(end[1], end[2])
			var out := cell - Vector2i(end[3], end[4])
			if key in ["ford", "wood", "road"] and not targets.has(cell): frame(cell, out)
			if link.requires != "open": bars(cell, out, NEEDS[link.requires])


func frame(cell: Vector2i, out: Vector2i) -> void:
	var arch := group("frame_%d_%d" % [cell.x, cell.y], middle(cell))
	arch.rotation.y = 0.0 if out.y else PI / 2
	# Near edges use short posts so the frame never hides the approach.
	var tall := out in [Vector2i.UP, Vector2i.LEFT]
	var h := 2.2 if tall else 0.6
	for x: float in [-0.44, 0.44]:
		block(Vector3(x, h / 2, 0), Vector3(0.16, h, 0.2), "timber", arch)
		block(Vector3(x, h + 0.07, 0), Vector3(0.24, 0.14, 0.28), "ffb747", arch)
	if tall:
		block(Vector3(0, h - 0.1, 0), Vector3(1.1, 0.2, 0.22), "timber", arch)
	for i in 3:
		block(Vector3(0, 0.03, i * 0.28 - 0.28), Vector3(0.8 - i * 0.18, 0.05, 0.12), "ffce68", arch)
	targets[cell] = arch.get_children()


func bars(cell: Vector2i, out: Vector2i, need: int) -> void:
	var barrier := group("bars_%d_%d" % [cell.x, cell.y], middle(cell) - Vector3(out.x, 0, out.y) * 0.34)
	barrier.rotation.y = 0.0 if out.y else PI / 2
	for i in 4:
		block(Vector3(i * 0.24 - 0.36, 0.42, 0), Vector3(0.09, 0.84, 0.09), "54303a", barrier)
	for y: float in [0.24, 0.66]:
		block(Vector3(0, y, 0.01), Vector3(1, 0.12, 0.12), "b33848", barrier)
	for i in 3:
		block(Vector3(i * 0.3 - 0.3, 0.66, 0.08), Vector3(0.1, 0.12, 0.02), "ffe18c", barrier)
	gates.append({"need": need, "node": barrier, "cell": cell})


func present(state: int) -> void:
	var lit := (state & 32) != 0
	var fresh := river != null and (lit != restored or not ground.albedo_texture)
	flags = state
	restored = lit
	for gate in gates:
		gate.node.visible = (flags & int(gate.need)) != int(gate.need)
	for pair in by_flag:
		var on := (flags & int(pair.bit)) != 0
		if pair.off: pair.off.visible = not on
		if pair.on: pair.on.visible = on
	if fresh:
		var sheet := atlas("day" if lit else "dusk")
		ground.albedo_texture = sheet
		river.set_shader_parameter("delta_map", sheet)
	for paint in flora:
		paint.albedo_color = Color("fff0d8") if lit else Color("979fd0")
	for light in glows:
		light.light_energy = 0.7 if lit else 1.9


# Mood only. Both settings keep unlit actors and landmark shapes readable.
func light(sun: DirectionalLight3D, sky: Environment) -> void:
	if ART.layout.has(key):
		sun.light_color = Color("ffe3b4") if restored else Color("a9b0ea")
		sun.light_energy = 0.52 if restored else 0.6
		sky.ambient_light_color = Color("ffeeda") if restored else Color("a5a4dc")
		sky.ambient_light_energy = 0.5 if restored else 0.58
		sky.background_color = Color("56708f") if restored else Color("222b4d")
	elif cave:
		sun.light_color = Color("c9b2dd")
		sun.light_energy = 0.4
		sky.ambient_light_color = Color("bda9ef")
		sky.ambient_light_energy = 0.52
		sky.background_color = Color("131326")
	else:
		sun.light_color = Color("ffe0b8")
		sun.light_energy = 0.42
		sky.ambient_light_color = Color("ffe6d2")
		sky.ambient_light_energy = 0.5
		sky.background_color = Color("171a2c")


func advance(delta: float, feet: Array, reduced: bool, snap := false) -> void:
	clock += delta
	if river:
		river.set_shader_parameter("reduced", reduced)
		river.set_shader_parameter("phase", int(clock * 2.5) * 2 % 16 if reduced else int(clock * 10) % 16)
	if beam:
		# Sweep the river bend. Reduced motion holds the beam over the pier.
		beam.rotation.y = 0.0 if reduced else sin(clock * 0.45) * 0.6
	if cave and key in ["lower", "vault"]:
		cave.apply_view("reduced" if reduced else "dim", flags, int(clock * 12), false)
	if torch: torch.position = feet[0] + Vector3(-0.4, 1.6, 0.2)
	reveal(delta, feet, reduced or snap)


# Lower only the scenery between the camera and the party or its next steps.
func reveal(delta: float, feet: Array, snap: bool) -> void:
	var watch := feet.duplicate()
	if cave and not river:
		var here := Vector2i(floori(feet[0].x), floori(feet[0].z))
		for side: Vector2i in SIDES:
			for i in range(1, 4):
				if not walkable(here + side * i): break
				watch.append(middle(here + side * i))
	for item in occluders:
		var away: bool = item.get("low", false)
		if cutaway and not away:
			for box: Array in item.boxes:
				for foot: Vector3 in watch:
					if covers(box[0], box[1], box[2], foot):
						away = true
						break
				if away: break
		if item.node:
			var goal: float = item.get("stub", 0.13) if away and cutaway else 1.0
			item.node.scale.y = goal if snap else move_toward(item.node.scale.y, goal, delta * 7)
		elif away != item.on:
			item.cut.call(away)
		item.on = away
