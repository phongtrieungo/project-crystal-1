# CH01-04 · A04-S02 rooms, extended to Keeper's Hall and Lamp House.
extends "res://interiors.gd"

const EXTRA := {"hall": ["sen", "castle"], "east": ["lamplighter", "house"]}
var shared: Dictionary
var skin := ""
var room_key := ""


func pigment(key: String, x: int, y: int) -> Color:
	var plan := kind
	if key == "crest" and skin: kind = skin
	var tint := super.pigment(key, x, y)
	kind = plan
	return tint


func paint(key: String) -> StandardMaterial3D:
	if key == "crest": return super.paint(key)
	if not shared.has(key):
		shared[key] = super.paint(key)
	return shared[key]


func table(unit: Node3D, lit: bool) -> void:
	block(unit, Vector3(0, 0.21, 0), Vector3(0.8, 0.42, 0.7), "54303a")
	block(unit, Vector3(0, 0.46, 0), Vector3(1, 0.1, 0.94), "a4603b")
	if lit:
		block(unit, Vector3(0, 0.62, 0), Vector3(0.22, 0.24, 0.22), "pane")
		block(unit, Vector3(0, 0.77, 0), Vector3(0.3, 0.07, 0.3), "54303a")
	else:
		block(unit, Vector3(0.1, 0.54, 0), Vector3(0.44, 0.07, 0.34), "fff0cf")


func furnish(cell: Vector2i) -> void:
	if not skin or (skin == "house" and cell.x <= 2 and cell.y <= 2):
		super.furnish(cell)
	elif skin == "castle" and (cell.x <= 2 and cell.y <= 2 or cell.y == 1):
		shelf(place(cell, "shelf"))
	else:
		table(place(cell, "table"), (cell.x + cell.y) % 2 == 0)


# Raise the near edges enough to read as solid without hiding the floor.
func curb(rows: Array) -> void:
	for z in rows.size():
		for x in rows[z].length():
			if rows[z][x] == "#" and z > 0 and x > 0:
				block(self, Vector3(x + 0.5, 0.12, z + 0.5), Vector3(1, 0.24, 1), "stone")


func furnish_map(key: String, zone: Dictionary, end: Array) -> void:
	curb(zone.grid)
	if not EXTRA.has(key):
		compose(key, zone, end)
		return
	var who: String = EXTRA[key][0]
	skin = EXTRA[key][1]
	# Reuse the west room shell. Its IDs are replaced with this room's own.
	compose("west", {"grid": zone.grid, "points": {"boatman": zone.points[who]}}, end)
	service = key + "." + who
	entrance = key + "." + key
	signboard.set_meta("point", service)
	sill.set_meta("point", entrance)
