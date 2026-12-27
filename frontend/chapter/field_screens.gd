# CH01-06 · Draw the current screen. Reads state only.
extends Control

const Hud := preload("res://field_hud.gd")
const FieldActor := preload("res://field_actor.gd")
const Script_ := preload("res://field_script.gd")
const INK := Color("0e2130f7")
const PAPER := Color("fff1ce")
const SOFT := Color("b9cbd0")
const GOLD := Color("ffcf70")
const MINT := Color("8de1cc")
const ROW := Color("1d4152")
var sheets := {}


func write(x: float, y: float, value: String, px: int, tint := PAPER, wide := -1.0, side := HORIZONTAL_ALIGNMENT_LEFT) -> void:
	draw_string(ThemeDB.fallback_font, Vector2(x, y), value, side, wide, px, tint)


func block(x: float, y: float, value: String, px: int, wide: float, tint := PAPER) -> void:
	draw_multiline_string(ThemeDB.fallback_font, Vector2(x, y), value, HORIZONTAL_ALIGNMENT_LEFT, wide, px, -1, tint)


func box(area: Rect2) -> void:
	draw_rect(area, INK)
	draw_rect(area, GOLD, false, 2)


# The south idle cell of a field sheet. head shows the top of it.
func figure(key: String, at: Vector2, times: float, head := false) -> void:
	if not sheets.has(key):
		var actor := FieldActor.new(key, 0)
		sheets[key] = actor.sprite.texture
		actor.free()
	var cell := Vector2(FieldActor.CAST.cell[0], FieldActor.CAST.cell[1])
	var from := Rect2(Vector2(4, 0) if head else Vector2.ZERO, Vector2(32, 30) if head else cell)
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	draw_texture_rect_region(sheets[key], Rect2(at, from.size * times), from)


func person(who: String) -> String:
	return ("hero." if who in ["ira", "neri", "toma", "vale"] else "folk.") + who


func list(game: Node, x: float, y: float, wide: float, step := 52.0) -> void:
	for i in game.rows.size():
		var row: Dictionary = game.rows[i]
		var area := Rect2(x, y + i * step, wide, step - 8)
		if i == game.focus:
			draw_rect(area, ROW)
			draw_rect(area, GOLD, false, 2)
			write(x + 14, area.position.y + 29, ">", 21, GOLD)
		write(x + 38, area.position.y + 29, row.label, 21, PAPER if i == game.focus else SOFT)
		write(x, area.position.y + 29, row.detail, 17, MINT, wide - 16, HORIZONTAL_ALIGNMENT_RIGHT)


func _draw() -> void:
	var game = get_parent()
	match game.mode:
		"title": title(game)
		"party": party(game)
		"intro", "talk": talk(game)
		"shop", "wear": shop(game)
		"inn": inn(game)
		"menu": menu(game)
	if game.veil > 0:
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.03, 0.05, 0.1, clampf(sin(game.veil / 1.4 * PI) * 1.6, 0, 1)))


func title(game: Node) -> void:
	draw_rect(Rect2(0, 0, 560, 720), Color("0c1b2bee"))
	draw_rect(Rect2(560, 0, 4, 720), GOLD)
	write(64, 150, "CHAPTER 01", 18, GOLD)
	write(60, 214, "The Fading Light", 52)
	block(64, 262, "The last ferry is somewhere beyond the bend, and the beacon has gone dark.", 19, 430, SOFT)
	list(game, 56, 340, 470, 56)
	var row: Dictionary = game.rows[game.focus]
	if row.id == "new" and not game.notice: block(64, 640, "The village plays the same in both. Your saved journey stays until you save the new one.", 16, 450, SOFT)
	if game.notice: block(64, 650, game.notice, 17, 450, GOLD)
	write(64, 700, "Up and Down   Choose        E or Enter   Select", 15, SOFT)


func party(game: Node) -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color("0c1b2bd9"))
	write(64, 78, "Who answers the bell?", 38)
	write(66, 112, "The first hero leads. Names and order are yours to change.", 18, SOFT)
	for i in 4:
		var hero: int = game.order[i]
		var info: Dictionary = Script_.HEROES[hero]
		var at := Vector2(64 + i * 292, 140)
		var here: bool = game.focus == i
		draw_rect(Rect2(at, Vector2(276, 416)), ROW if here else INK)
		draw_rect(Rect2(at, Vector2(276, 416)), GOLD if here else Color("3b5966"), false, 3 if here else 1)
		figure("hero." + info.key, at + Vector2(48, 8), 4.5)
		if i == 0: write(at.x + 14, at.y + 28, "LEADER", 14, GOLD)
		var called: String = game.editing + "_" if here and game.typing else game.names[hero]
		write(at.x, at.y + 312, called, 26, GOLD if here and game.typing else PAPER, 276, HORIZONTAL_ALIGNMENT_CENTER)
		write(at.x, at.y + 338, "%s   •   %s" % [info.life, info.role], 15, MINT, 276, HORIZONTAL_ALIGNMENT_CENTER)
		var stat: Array = [[12, 4, 0], [8, 2, 1], [10, 3, 0], [9, 2, 0]][hero]
		write(at.x, at.y + 370, "Health %d    Power %d    Spells %d" % stat, 15, PAPER, 276, HORIZONTAL_ALIGNMENT_CENTER)
		write(at.x, at.y + 396, info.line, 14, SOFT, 276, HORIZONTAL_ALIGNMENT_CENTER)
	for i in 2:
		var area := Rect2(410 + i * 260, 580, 236, 50)
		var here: bool = game.focus == 4 + i
		draw_rect(area, ROW if here else INK)
		draw_rect(area, GOLD if here else Color("3b5966"), false, 3 if here else 1)
		write(area.position.x, 612, ("> " if here else "") + ["Begin", "Back"][i], 22, PAPER, area.size.x, HORIZONTAL_ALIGNMENT_CENTER)
	var help := "Left and Right   Choose a hero        E   Rename        Shift + Left or Right   Move        Down   Begin"
	if game.typing: help = "Type a name of up to 12 letters        Enter   Keep        Esc   Cancel"
	elif game.focus > 3: help = "E   Select        Up   Edit the party        Esc   Back to title"
	write(0, 676, game.notice if game.notice else help, 17, GOLD if game.notice else SOFT, 1280, HORIZONTAL_ALIGNMENT_CENTER)


func talk(game: Node) -> void:
	var who: String = Script_.OPENING[game.page].who if game.mode == "intro" else game.lines[game.page][0]
	var text: String = game.page_text()
	box(Rect2(120, 516, 1040, 180))
	var x := 156.0
	if who:
		draw_rect(Rect2(140, 536, 140, 140), ROW)
		figure(person(who), Vector2(146, 552), 4, true)
		write(306, 566, game.label(who), 21, GOLD)
		x = 306
	block(x, 602 if who else 574, text.left(int(game.shown)), 23, 1130 - x)
	var ready: bool = game.shown >= text.length()
	write(120, 684, "E   Continue        Esc   Skip" if ready else "E   Show all", 15, SOFT, 1016, HORIZONTAL_ALIGNMENT_RIGHT)


func purse(game: Node, x: float, y: float) -> void:
	var s: Dictionary = game.last_state
	write(x, y, "%d coins" % s.coins, 24, GOLD)
	write(x + 130, y, "Tonics %d      Reed guards in pack %d" % [s.tonics, s.guards], 18, SOFT)


func shop(game: Node) -> void:
	box(Rect2(200, 130, 880, 460))
	write(232, 178, "Who should wear it?" if game.mode == "wear" else "Outfitter", 30)
	purse(game, 620, 178)
	list(game, 226, 206, 400, 54)
	var row: Dictionary = game.rows[game.focus]
	if row.id == "buy":
		var item: Dictionary = Script_.ITEMS[row.item]
		write(660, 240, item.name, 25, GOLD)
		block(660, 276, item.text, 18, 390)
		var left := int(game.last_state.coins) - int(item.price)
		write(660, 382, "Price %d   •   %s" % [item.price, "leaves %d coins" % left if left >= 0 else "you need %d more" % -left], 18, MINT if left >= 0 else Color("ff9c86"))
		if row.item == 1:
			for i in 4:
				var member: Dictionary = game.last_state.party[i]
				write(660, 418 + i * 27, member.name, 17)
				write(810, 418 + i * 27, "Wears a reed guard" if member.guard else "Armor 0  →  1", 17, SOFT)
	elif row.id == "wear":
		var member: Dictionary = game.last_state.party[row.slot]
		figure("hero." + Script_.HEROES[int(member.hero)].key, Vector2(770, 210), 4)
		write(660, 486, "Health %d of %d      Armor %d" % [member.hp, member.max_hp, member.guard], 18, PAPER, 390, HORIZONTAL_ALIGNMENT_CENTER)
	if game.notice: write(232, 536, game.notice, 19, GOLD)
	write(232, 570, "Up and Down   Choose        E   Select        Esc   Leave", 15, SOFT)


func inn(game: Node) -> void:
	box(Rect2(340, 230, 600, 270))
	write(372, 280, "Riverside Inn", 30)
	purse(game, 372, 318)
	list(game, 366, 346, 548, 54)
	write(372, 482, "A night restores everyone’s health and spells.", 16, SOFT)


func menu(game: Node) -> void:
	box(Rect2(160, 40, 960, 640))
	write(196, 92, "The party", 32)
	purse(game, 640, 92)
	for i in 4:
		var member: Dictionary = game.last_state.party[i]
		var info: Dictionary = Script_.HEROES[int(member.hero)]
		var area := Rect2(190, 112 + i * 88, 900, 80)
		var here: bool = game.focus == i
		draw_rect(area, ROW if here else Color("132c3b"))
		if here: draw_rect(area, GOLD, false, 2)
		figure("hero." + info.key, area.position + Vector2(12, 4), 2.4, true)
		write(290, area.position.y + 32, ("> " if here else "") + member.name, 22, GOLD if here else PAPER, 260)
		write(290, area.position.y + 60, "%s   •   %s" % [info.life, info.role], 15, MINT)
		write(560, area.position.y + 32, "Health %d/%d     Power %d     Spells %d/%d     Armor %d" % [member.hp, member.max_hp, member.power, member.charges, member.max_charges, member.guard], 17)
		write(560, area.position.y + 60, game.rows[i].detail, 15, SOFT)
	for i in range(4, game.rows.size()):
		var row: Dictionary = game.rows[i]
		var area := Rect2(190 + (i - 4) % 2 * 456, 476 + (i - 4) / 2 * 56, 444, 48)
		var here: bool = game.focus == i
		draw_rect(area, ROW if here else Color("132c3b"))
		if here: draw_rect(area, GOLD, false, 2)
		write(area.position.x + 18, area.position.y + 31, ("> " if here else "") + row.label, 20, PAPER if here else SOFT)
		write(area.position.x, area.position.y + 31, row.detail, 15, MINT, 428, HORIZONTAL_ALIGNMENT_RIGHT)
	write(196, 616, game.notice, 18, GOLD)
	write(196, 656, "Up and Down   Choose        E   Select        Esc   Close", 15, SOFT)
