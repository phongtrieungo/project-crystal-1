# A04-S02 · dress the field snapshot. All positions are tile centers.
extends "res://exteriors.gd"

const ROOMS := {
	"west": ["house","boatman","villager","Boatman"],
	"inn": ["inn","host","keeper","Innkeeper"],
	"shop": ["shop","merchant","vendor","Merchant"]
}
const BOOKS := ["983f39","418088","d68c43","454569","807995"]
var modules := {}
var signboard: MeshInstance3D
var service: String
var entrance: String
var npc: Vector2i
var door: Vector2i


func place(cell: Vector2i, id: String) -> Node3D:
	var prop := Node3D.new()
	add_child(prop)
	prop.position = Vector3(cell.x+0.5,0,cell.y+0.5)
	prop.name = id+"_"+str(cell.x)+"_"+str(cell.y)
	prop.set_meta("prop",id)
	modules[cell] = prop
	return prop


func shelf(unit: Node3D) -> void:
	block(unit,Vector3(0,0.9,-0.2),Vector3(0.94,1.8,0.22),"54303a")
	for x in [-0.44,0.44]:
		block(unit,Vector3(x,0.92,0),Vector3(0.1,1.84,0.72),"timber")
	for row in 4:
		block(unit,Vector3(0,0.08+row*0.58,0),Vector3(0.98,0.11,0.76),"a4603b")
		if row == 3: break
		for i in 5:
			var h := 0.33+0.04*((i+row)%4)
			block(unit,Vector3(-0.3+i*0.15,0.13+row*0.58+h/2,0.17),
				Vector3(0.13,h,0.29),BOOKS[(i+row*2)%5])


func bed(unit: Node3D, head: bool) -> void:
	block(unit,Vector3(0,0.18,0),Vector3(0.96,0.36,1),"timber")
	block(unit,Vector3(0,0.43,0),Vector3(0.9,0.21,0.99),"fff0c2")
	if head:
		block(unit,Vector3(0,0.57,-0.4),Vector3(0.98,0.91,0.12),"timber")
		block(unit,Vector3(0,0.61,-0.12),Vector3(0.68,0.15,0.37),"fff7dd")
		block(unit,Vector3(0,0.57,0.36),Vector3(0.92,0.1,0.28),"e49846")
	else:
		block(unit,Vector3(0,0.54,0),Vector3(0.92,0.16,1),"346875")
		for z in [0.18,0.31]:
			block(unit,Vector3(0,0.63,z),Vector3(0.92,0.03,0.06),"f9c765")


func furnish(cell: Vector2i) -> void:
	var x := cell.x
	var z := cell.y
	if x <= 2 and z <= 2:
		var stairs := place(cell,"steps")
		for i in 4:
			var h := 0.16*(4*(3-z)-i)
			block(stairs,Vector3(0,h/2,-0.375+i*0.25),Vector3(1,h,0.25),"timber")
			block(stairs,Vector3(0,h,0.25*i-0.28),Vector3(1,0.04,0.05),"ebb65f")
	elif kind == "shop" and z == 3 and x < 7:
		var counter := place(cell,"counter")
		counter.set_meta("point",service)
		block(counter,Vector3(0,0.23,0),Vector3(1,0.46,0.65),"timber")
		block(counter,Vector3(0,0.48,0),Vector3(1,0.11,0.82),"e4a057")
		block(counter,Vector3(0,0.25,0.34),Vector3(0.5,0.13,0.05),"553043")
		if x == 2:
			block(counter,Vector3(0,0.64,0),Vector3(0.42,0.18,0.57),"fff0cf")
		elif x in [1,3]:
			block(counter,Vector3(0,0.66,0),Vector3(0.24,0.25,0.24),"438482")
			block(counter,Vector3(0,0.84,0),Vector3(0.13,0.11,0.13),"ffcb73")
	elif (kind == "inn" and x == 8) or (kind == "house" and x == 2):
		bed(place(cell,"bed"),z == 5 if kind == "house" else z in [1,4])
	elif kind == "shop" or (x == 7 and z < 4):
		shelf(place(cell,"shelf"))
	else:
		var chest := place(cell,"trunk")
		if kind == "house" and x == 6:
			chest.scale = Vector3(0.78,0.5,0.78)
			chest.position.x += 0.12
		block(chest,Vector3(0,0.3,0),Vector3(0.87,0.6,0.72),"door")
		for y in [0.12,0.47]:
			block(chest,Vector3(0,y,0),Vector3(0.91,0.08,0.76),"54303a")
		block(chest,Vector3(0,0.39,0.4),Vector3(0.15,0.21,0.06),"ffbf52")


func compose(key: String, room: Dictionary, end: Array) -> void:
	var spec: Array = ROOMS[key]
	kind = spec[0]
	service = key+"."+spec[1]
	entrance = key+"."+key
	var point: Array = room.points[spec[1]]
	npc = Vector2i(point[0],point[1])
	door = Vector2i(end[1],end[2])
	add_child(shell)
	add_child(rear)
	shell.add_child(hinge)
	for z in room.grid.size():
		for x in room.grid[z].length():
			var mark: String = room.grid[z][x]
			var center := Vector3(x+0.5,0,z+0.5)
			if mark == "#":
				if z == 0:
					wall(rear,center,false,x in [3,7])
				elif x == 0:
					wall(rear,center,true,z in [4,6])
				else:
					block(shell,center+Vector3.DOWN*0.05,Vector3(1,0.13,1),"stone")
				continue
			if mark == "D":
				sill = block(self,center+Vector3.DOWN*0.04,Vector3(1,0.08,1),"paving")
				sill.set_meta("point",entrance)
				for dx in [-0.58,0.58]:
					block(shell,center+Vector3(dx,0.18,0),Vector3(0.12,0.36,0.86),"ffbd55")
				continue
			block(self,center+Vector3.DOWN*0.07,Vector3(1,0.12,1),"timber")
			if mark == "B": furnish(Vector2i(x,z))
			elif x in [4,5,6] and z >= 4:
				block(self,center+Vector3.DOWN*0.01,Vector3(1,0.02,1),ROOFS[kind])
				if x != 5:
					block(self,center+Vector3(0.39*(x-5),0.001,0),Vector3(0.06,0.003,1),"ffcb73")
	# A woven border and diamond lead back to the threshold.
	for z in [4,7]:
		block(self,Vector3(5.5,0.003,z+0.5),Vector3(2.8,0.004,0.06),"ffcb73")
	for r in [0.87,0.65,0.35]:
		var stitch := block(self,Vector3(5.5,0.01-r*0.006,6),Vector3(r,0.002,r),
			ROOFS[kind] if r == 0.65 else "ffcb73")
		stitch.rotation.y = PI/4
	for x in [1.5,9.5]:
		block(rear,Vector3(x,1.85,0.82),Vector3(0.14,1.1,0.23),"553043")
		block(rear,Vector3(x,1.93,0.97),Vector3(0.4,0.64,0.3),"pane")
		block(rear,Vector3(x,2.26,0.97),Vector3(0.52,0.13,0.39),"a34b36")
	signboard = block(rear,Vector3(5.5,1.51,0.77),Vector3(1.3,1.3,0.12),"crest")
	signboard.set_meta("point",service)
