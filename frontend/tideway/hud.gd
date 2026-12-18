extends Control

const INK := Color("102133")
const PAPER := Color("fff2cf")
const GOLD := Color("ffcb63")
const FOAM := Color("94e5d6")
const MUTED := Color("c0d6dc")
var font := ThemeDB.fallback_font
var large := false


func panel(x: float, y: float, w: float, h: float) -> void:
	draw_rect(Rect2(x+4,y+5,w,h),Color("09152977"))
	draw_rect(Rect2(x,y,w,h),INK)
	draw_rect(Rect2(x+4,y+4,w-8,h-8),Color("406173"),false,1.5)


func label(x: float, y: float, text: String, size: int, color: Color, width := 900.0) -> void:
	var px := size + (3 if large else 0)
	while font.get_string_size(text,HORIZONTAL_ALIGNMENT_LEFT,-1,px).x > width and px > 14: px -= 1
	draw_string(font,Vector2(x,y),text,HORIZONTAL_ALIGNMENT_LEFT,width,px,color)


func choice_at(pos: Vector2) -> int:
	if pos.x < 890 or pos.x > 1236 or pos.y < 286: return -1
	return floori((pos.y-286)/52)


func _draw() -> void:
	var game := get_parent()
	var title: bool = game.title_screen
	var state: Dictionary = game.last_state
	large = game.text_scale_index != 0
	panel(866,26,390,609)
	panel(24,26,800,108)
	label(48,59,"P R O J E C T    C R Y S T A L     /     T I D E W A Y",15,GOLD)
	label(48,108,"The Glass Sea" if title else game.NAMES[int(state.place)],36,PAPER,450)
	if not title:
		label(570,100,("CLASSIC" if game.profile == 1 else "ENHANCED") + "    •    %d coins" % int(state.coins),18,FOAM,228)
	label(894,70,"TIDEWAY" if title else ("VICTORY" if state.ended else ("BATTLE" if state.battle else "JOURNEY")),26,GOLD)
	draw_line(Vector2(894,89),Vector2(1228,89),Color("406173"),2)
	if title:
		label(894,132,"The beacon has gone dark.",21,PAPER,331)
		label(894,172,"Find the pearl. Climb the spire.",18,MUTED,331)
		label(894,201,"Bring the light home.",18,MUTED,331)
		label(894,249,"Enhanced retargets fallen foes.",16,FOAM,331)
	elif state.battle:
		label(894,134,"Turn   •   " + ("Neri" if state.actor else "Ira"),25,PAPER)
		label(894,172,"Guard I     Fallen",19,MUTED)
		label(894,208,"Guard II    %d / 8 HP" % int(state.hp[1]),21,GOLD)
		label(894,249,"Neri   •   %d charge left" % int(state.charge),18,FOAM)
	else:
		label(894,130,"Neri   •   " + ("Conductor" if state.class_id == 7 else "Spark"),22,PAPER)
		label(894,165,("Rod in bag" if state.rod else "Rod equipped")+"    /    %d charge" % int(state.charge),18,MUTED,330)
		var items: Array = ["Pass","Skiff","Lens","Ember","Pearl","Seal","Blessing"]
		for i in range(7):
			var on := (int(state.flags) & (1<<i)) != 0
			label(894+(i%4)*84,211+floori(i/4.0)*31,items[i],17,GOLD if on else Color("8599a9"),80)
	for i in range(game.choices.size()):
		var selected: bool = game.cursor == i
		draw_rect(Rect2(890,286+i*52,342,46),GOLD if selected else Color("20394c"))
		label(906,317+i*52,("›   " if selected else "    ")+str(game.choices[i][0]),19,INK if selected else PAPER,307)
	label(894,600,"Reduced motion" if game.reduced else "Full motion",16,FOAM)
	label(1104,600,"T   Text +" if not large else "T   Text −",16,MUTED)
	panel(24,527,800,108)
	label(48,569,game.objective(),23,GOLD,751)
	label(48,607,game.message,19,PAPER,751)
	panel(24,655,1232,48)
	label(46,686,"↑ ↓  Choose     Enter / A  Confirm     F5 / X  Save     F9 / Y  Load     Q / LB  Motion     T / RB  Text     Esc / Start  Menu",17,PAPER,1186)
