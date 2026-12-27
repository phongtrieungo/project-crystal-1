extends Control

const INK := Color("102635f5")
const PAPER := Color("fff1ce")
const GOLD := Color("ffcf70")
const MINT := Color("8de1cc")


func text(x: float, y: float, value: String, size_px: int, tint := PAPER) -> void:
	draw_string(ThemeDB.fallback_font, Vector2(x,y), value, HORIZONTAL_ALIGNMENT_LEFT,-1,size_px,tint)


func _draw() -> void:
	var game = get_parent()
	var s: Dictionary = game.last_state
	var zone: Dictionary = game.WORLD.maps[s.map]
	var leader := Vector2i(s.trail[0][0], s.trail[0][1])
	draw_rect(Rect2(24,24,388,92),INK)
	draw_rect(Rect2(24,24,5,92),GOLD)
	text(46,53,"01   /   THE FADING LIGHT",15,GOLD)
	text(46,92,zone.name,27)
	draw_rect(Rect2(1012,24,244,92),INK)
	text(1032,54,("Classic" if s.profile==1 else "Enhanced")+"    •    "+game.FACES[int(s.facing)],19,MINT)
	text(1032,90,"Ira   Neri   Toma   Vale",18)
	var hint := "Find Sen in Keeper’s Hall under the teal roof."
	if int(s.flags) & 1: hint = "Follow the path northeast on screen to the north gate."
	if s.map == "wood": hint = "Follow the high path north."
	if s.map == "hall": hint = "Face Sen and press E." if not (int(s.flags)&1) else "Return through the south door."
	for link: Dictionary in game.WORLD.links.values():
		for i in range(2):
			var end: Array = link.ends[i]
			if end[0] != s.map or leader != Vector2i(end[3],end[4]): continue
			var d: int = game.DELTAS.find(Vector2i(end[1],end[2])-leader)
			hint = ("E   •   " if int(s.facing)==d else "Shift + "+str(["Up","Right","Down","Left"][d])+" to face "+game.FACES[d]+"   •   ") + game.WORLD.maps[link.ends[1-i][0]].name
	if game.notice: hint = game.notice
	if s.contact: hint = "Encounter boundary   •   Esc to retreat"
	draw_rect(Rect2(24,606,1232,90), INK)
	text(46,642,hint,22,GOLD)
	text(46,677,"Arrows / WASD   Walk      Shift + direction   Turn      E   Use      F5   Save      F9   Load      1 / 2   New Classic / Enhanced      R   Motion",17)
