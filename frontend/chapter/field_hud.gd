extends Control

const INK := Color("102635f5")
const PAPER := Color("fff1ce")
const GOLD := Color("ffcf70")
const MINT := Color("8de1cc")
const PEOPLE := {"sen": "Sen", "merchant": "the outfitter", "host": "the innkeeper",
	"boatman": "the boatman", "lamplighter": "the lamplighter", "lantern": "the beacon",
	"ferry": "the mooring", "flood_mark": "the flood mark", "fork": "the signpost", "reflection": "the reflection"}


func text(x: float, y: float, value: String, size_px: int, tint := PAPER) -> void:
	draw_string(ThemeDB.fallback_font, Vector2(x,y), value, HORIZONTAL_ALIGNMENT_LEFT,-1,size_px,tint)


# One standing goal per stage. It never depends on having read the dialogue.
func objective(s: Dictionary) -> String:
	var flags := int(s.flags)
	if flags & 32: return "Take the east road from Reedwood toward Kite Harbor."
	if flags & 16: return "Carry the lens back to Sen in Keeper’s Hall."
	match s.map:
		"wood": return "Follow the high path north to Echo Cave." if flags & 2 else "Follow the path through Reedwood."
		"upper": return "Find the stairs beyond the lantern reflection."
		"lower": return "Enter the north passage." if flags & 12 == 12 else "Align both mirrors to open the north passage."
		"vault": return "Face the Warden."
	if not flags & 1:
		return "Talk to Sen." if s.map == "hall" else "Find Sen in Keeper’s Hall, under the teal roof."
	return "Take the street northeast to the north gate." if s.map == "ford" else "Leave by the south door, then take the north gate."


# What E would do here, or which key turns toward it.
func prompt(game: Node, s: Dictionary) -> String:
	var leader := Vector2i(s.trail[0][0], s.trail[0][1])
	var near := {}
	for link: Dictionary in game.WORLD.links.values():
		for i in 2:
			var end: Array = link.ends[i]
			if end[0] == s.map and leader == Vector2i(end[3], end[4]):
				near[Vector2i(end[1], end[2])] = "enter " + game.WORLD.maps[link.ends[1-i][0]].name
	var points: Dictionary = game.WORLD.maps[s.map].points
	for who: String in points:
		if PEOPLE.has(who):
			var talk: bool = game.WORLD.maps[s.map].grid[points[who][1]][points[who][0]] == "N"
			near[Vector2i(points[who][0], points[who][1])] = ("talk to " if talk else "look at ") + PEOPLE[who]
	var ahead: Vector2i = leader + game.DELTAS[int(s.facing)]
	if near.has(ahead): return "E   •   " + near[ahead].substr(0, 1).to_upper() + near[ahead].substr(1)
	for d in 4:
		if near.has(leader + game.DELTAS[d]):
			return "Press %s to face, then E to %s" % [["Up","Right","Down","Left"][d], near[leader + game.DELTAS[d]]]
	return ""


func _draw() -> void:
	var game = get_parent()
	var s: Dictionary = game.last_state
	var title: String = game.WORLD.maps[s.map].name
	var wide := maxf(388, ThemeDB.fallback_font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 27).x + 48)
	draw_rect(Rect2(24,24,wide,92),INK)
	draw_rect(Rect2(24,24,5,92),GOLD)
	text(46,53,"01   /   THE FADING LIGHT",15,GOLD)
	text(46,92,title,27)
	draw_rect(Rect2(1012,24,244,92),INK)
	text(1032,54,"Classic" if s.profile==1 else "Enhanced",19,MINT)
	text(1032,90,"%d coins   •   %d %s" % [s.coins, s.tonics, "tonic" if s.tonics == 1 else "tonics"],18)
	# An open screen shows its own keys.
	if str(game.get("mode")) in ["talk", "shop", "wear", "inn"]: return
	var first := objective(s)
	var hint := prompt(game, s)
	if hint: first = hint
	if game.notice: first = game.notice
	if s.contact: first = "A prowler bars the path. Press Esc to step back. Fights arrive in a later build."
	draw_rect(Rect2(24,606,1232,90), INK)
	text(46,642,first,22,GOLD)
	text(46,677,"Arrows or WASD   Walk        E   Talk or use        Tab   Party and save        F5   Quick save        R   Motion",17)
