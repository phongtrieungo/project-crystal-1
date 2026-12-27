# CH01-06 · New Game to the forest gate. Screens send one intent and redraw from the reply.
extends "res://field.gd"

const Script_ := preload("res://field_script.gd")
const MAPS := ["ford", "hall", "shop", "inn", "west", "east", "wood", "upper", "lower", "vault", "road"]
const REVEAL := 55.0
var mode := "field"
var focus := 0
var rows: Array[Dictionary] = []
var screens: Control
var quiet := false # Field replays drive the map directly.
var lines: Array = []
var page := 0
var shown := 0.0
var after := Callable()
var chosen := 1
var order := [0, 1, 2, 3]
var names: Array[String] = []
var editing := ""
var typing := false
var veil := 0.0
var saved := ""
var warned := false


func _ready() -> void:
	screens = preload("res://field_screens.gd").new()
	super._ready()
	add_child(screens)
	screens.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var folder := OS.get_environment("CRYSTAL_FIELD_TEST")
	if not folder.is_empty():
		var request: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("input.json")))
		quiet = not request.get("play", false)
	if not quiet: open_title()


func refresh() -> void:
	panel.visible = mode in ["field", "talk", "shop", "wear", "inn"]
	panel.queue_redraw()
	if screens: screens.queue_redraw()


func enter(next: String, items: Array[Dictionary] = [], at := 0) -> void:
	mode = next
	rows = items
	focus = at
	held = -1
	typing = false
	town_camera.h_offset = 0
	refresh()


func settled() -> bool:
	if veil > 0: return false
	if mode in ["talk", "intro"] and shown < page_text().length(): return false
	for i in actors.size():
		if actors[i].position != spot(i): return false
	return true


func _process(delta: float) -> void:
	super._process(delta)
	if mode in ["talk", "intro"]:
		shown += delta * REVEAL if motion_mode != "reduced" else 9999.0
		screens.queue_redraw()
	if veil > 0:
		veil = maxf(0, veil - delta)
		screens.queue_redraw()


func label(hero_key: String) -> String:
	for member: Dictionary in last_state.party:
		if Script_.HEROES[int(member.hero)].key == hero_key: return member.name
	return panel.PEOPLE.get(hero_key, "").trim_prefix("the ").capitalize()


func fill(value: String) -> String:
	for hero: Dictionary in Script_.HEROES:
		value = value.replace("{%s}" % hero.key, label(hero.key))
	return value


# Title and setup.
func open_title() -> void:
	last_state = dispatch("start 1")
	view_key = ""
	notice = ""
	sync_field(true)
	for i in actors.size(): actors[i].aim(spot(i), 2, true, false)
	var items: Array[Dictionary] = []
	for profile in [1, 2]:
		last_state.profile = profile
		var found := find_save()
		if found.is_empty():
			if FileAccess.file_exists(slot()): notice = "One saved journey could not be read. It was left untouched."
			continue
		# Place and leader come straight from the validated bytes.
		var raw: PackedByteArray = str(found.data).hex_decode()
		var place: String = WORLD.maps[MAPS[raw[9 if found.old else 17]]].name
		items.append({"id": "continue", "profile": profile, "label": "Continue   •   " + ("Classic" if profile == 1 else "Enhanced"), "detail": place})
	last_state.profile = 1
	items.append({"id": "new", "profile": 1, "label": "New Game   •   Classic", "detail": "Traditional rules"})
	items.append({"id": "new", "profile": 2, "label": "New Game   •   Enhanced", "detail": "Modern rules"})
	items.append({"id": "quit", "label": "Quit", "detail": ""})
	enter("title", items)
	# Bring the party out from behind the panel.
	town_camera.h_offset = -4.6


func open_setup(profile: int) -> void:
	chosen = profile
	order = [0, 1, 2, 3]
	names = ["Ira", "Neri", "Toma", "Vale"]
	enter("party", [], 4)


func begin_journey() -> void:
	var raw := PackedByteArray()
	for hero: int in order:
		var part := names[hero].to_utf8_buffer()
		part.resize(24)
		raw.append_array(part)
	var row := dispatch("begin %d %d%d%d%d %s" % [chosen, order[0], order[1], order[2], order[3], raw.hex_encode()])
	result = int(row.status)
	if result:
		notice = "Check the party’s names."
		refresh()
		return
	last_state = row
	view_key = ""
	notice = ""
	saved = ""
	sync_field(true)
	page = 0
	shown = 0
	enter("intro")
	scenery.show_beacon(true)


func page_text() -> String:
	return fill(Script_.OPENING[page].text if mode == "intro" else lines[page][1])


func next_page() -> void:
	if shown < page_text().length():
		shown = 9999
		refresh()
		return
	page += 1
	shown = 0
	if mode == "intro":
		if page >= Script_.OPENING.size(): end_opening()
		else: scenery.show_beacon(Script_.OPENING[page].beacon)
	elif page >= lines.size():
		page = 0
		enter("field")
		if after.is_valid():
			var follow := after
			after = Callable()
			follow.call()
	refresh()


func end_opening() -> void:
	page = 0
	scenery.show_beacon(false)
	enter("field")


# Conversation, trade and rest.
func say(script: Array, then := Callable()) -> void:
	lines = script
	page = 0
	shown = 0
	after = then
	notice = ""
	enter("talk")


func here(cell: Vector2i) -> String:
	var points: Dictionary = WORLD.maps[view_key].points
	return str(points.find_key([cell.x, cell.y]))


func answer(event: int) -> void:
	var ahead: Vector2i = Vector2i(last_state.trail[0][0], last_state.trail[0][1]) + DELTAS[int(last_state.facing)]
	var who := here(ahead)
	var flags := int(last_state.flags)
	if event == 4: say(Script_.SEN_FIRST)
	elif event == 9:
		var text: String = Script_.LOOK_AFTER.get(who, "") if flags & 32 else ""
		say([["", text if text else Script_.LOOK.get(who, "Nothing more to see.")]])
	elif event == 8:
		match who:
			"sen": say(Script_.SEN_AFTER if flags & 32 else Script_.SEN_LENS if flags & 16 else Script_.SEN_AGAIN)
			"merchant": say(Script_.TALK.merchant, open_shop)
			"host":
				if last_state.rested: say(Script_.TALK.rested)
				else: say(Script_.TALK.host, open_inn)
			_: say(Script_.TALK.get(who, [["", "They nod."]]))


func open_shop(at := 0) -> void:
	var items: Array[Dictionary] = []
	for id: int in Script_.ITEMS:
		items.append({"id": "buy", "item": id, "label": Script_.ITEMS[id].name, "detail": "%d coins" % Script_.ITEMS[id].price})
	items.append({"id": "leave", "label": "Leave", "detail": ""})
	enter("shop", items, at)


func open_wear() -> void:
	var items: Array[Dictionary] = []
	for i in 4:
		items.append({"id": "wear", "slot": i, "label": last_state.party[i].name,
			"detail": "Already wears one" if last_state.party[i].guard else "No armor"})
	items.append({"id": "carry", "label": "Carry it for now", "detail": ""})
	enter("wear", items)


func open_inn() -> void:
	var price := int(last_state.rest_price)
	enter("inn", [{"id": "rest", "label": "Stay the night", "detail": "%d coins" % price if price else "On the house"},
		{"id": "leave", "label": "Not tonight", "detail": ""}])


func open_menu(at := 0) -> void:
	var items: Array[Dictionary] = []
	for i in 4:
		var member: Dictionary = last_state.party[i]
		var detail := "Wears a reed guard   •   E to take it off" if member.guard else ("E to put on a reed guard" if last_state.guards else "No armor")
		items.append({"id": "hero", "slot": i, "label": member.name, "detail": detail})
	items.append({"id": "save", "label": "Save", "detail": "F5"})
	items.append({"id": "load", "label": "Load last save", "detail": ""})
	items.append({"id": "title", "label": "Return to title", "detail": ""})
	items.append({"id": "back", "label": "Close", "detail": "Tab or Esc"})
	enter("menu", items, at)


func act(line: String) -> bool:
	var row := dispatch(line)
	result = int(row.status)
	last_event = int(row.event)
	last_state = row
	return result == 0


func choose() -> void:
	if rows.is_empty(): return
	var row := rows[focus]
	var keep := focus
	if row.id != "title": warned = false
	match row.id:
		"new": open_setup(row.profile)
		"quit": get_tree().quit()
		"continue":
			last_state.profile = row.profile
			if load_field():
				saved = last_state.bytes
				enter("field")
			else:
				notice = "That save could not be opened."
				refresh()
		"buy":
			var item: Dictionary = Script_.ITEMS[row.item]
			if act("buy %d" % row.item):
				notice = "Bought a %s. %d coins left." % [str(item.name).to_lower(), last_state.coins]
				if row.item == 1: open_wear()
				else: open_shop(keep)
			else:
				notice = "Not enough coins. You need %d more." % (int(item.price) - int(last_state.coins)) if result == 18 else "That is not for sale."
				refresh()
		"wear":
			if act("equip %d 1" % row.slot): notice = "%s puts on the reed guard." % last_state.party[row.slot].name
			else:
				notice = "%s already wears one." % last_state.party[row.slot].name
				refresh()
				return
			open_shop()
		"carry":
			notice = "The reed guard is in your pack. Press Tab later to put it on."
			open_shop()
		"rest":
			if act("rest"):
				veil = 0.0 if motion_mode == "reduced" else 1.4
				notice = "Morning. Health and spells are restored."
			enter("field")
		"leave":
			notice = ""
			enter("field")
		"hero":
			var worn := int(last_state.party[row.slot].guard)
			if act("equip %d %d" % [row.slot, 1 - worn]): notice = "Reed guard %s." % ("put on" if not worn else "returned to your pack")
			else: notice = "No spare reed guard. The outfitter sells them for 6 coins."
			open_menu(keep)
		"save":
			result = 0 if save_field() else 10
			if result == 0: saved = last_state.bytes
			notice = "Journey saved" if result == 0 else "Could not save. Your last save is unchanged."
			refresh()
		"load":
			if load_field():
				saved = last_state.bytes
				enter("field")
			else:
				result = 10
				notice = "No saved journey to load"
				refresh()
		"title":
			if last_state.bytes != saved and not warned:
				warned = true
				notice = "You have unsaved progress. Press E again to leave without saving."
				refresh()
			else: open_title()
		"back":
			notice = ""
			enter("field")


# Walking into something solid turns the party toward it, so E works without a turn key.
func command(op: int, d: int) -> void:
	super.command(op, d)
	if quiet: return
	if op == 0 and result == 16 and int(last_state.facing) != d:
		super.command(1, d)
	if result == 0 and last_event in [4, 8, 9]: answer(last_event)


func _unhandled_key_input(event: InputEvent) -> void:
	if quiet:
		super._unhandled_key_input(event)
		return
	if not event is InputEventKey: return
	var key: int = event.keycode
	if mode == "field":
		if event.pressed and not event.echo and not last_state.contact and key in [KEY_TAB, KEY_ESCAPE, KEY_M]:
			notice = ""
			open_menu()
		elif key not in [KEY_1, KEY_2]:
			super._unhandled_key_input(event)
			if event.pressed and key == KEY_F5 and result == 0: saved = last_state.bytes
		get_viewport().set_input_as_handled()
		return
	get_viewport().set_input_as_handled()
	if not event.pressed or (event.echo and not typing): return
	result = 0
	last_event = 0
	if typing: type(event)
	elif key == KEY_R and mode != "title":
		motion_mode = "full" if motion_mode == "reduced" else "reduced"
		notice = "Reduced motion" if motion_mode == "reduced" else "Full motion"
	elif mode in ["talk", "intro"]:
		if key in [KEY_ENTER, KEY_SPACE, KEY_E]: next_page()
		elif key == KEY_ESCAPE:
			if mode == "intro": end_opening()
			else:
				page = lines.size() - 1
				shown = 9999
				next_page()
	elif mode == "party": setup_key(event)
	else: list_key(key)
	refresh()


func list_key(key: int) -> void:
	if key in [KEY_UP, KEY_W, KEY_DOWN, KEY_S]:
		focus = posmod(focus + (1 if key in [KEY_DOWN, KEY_S] else -1), rows.size())
		notice = ""
		warned = false
	elif key in [KEY_ENTER, KEY_SPACE, KEY_E]: choose()
	elif key in [KEY_ESCAPE, KEY_TAB]:
		notice = ""
		if mode == "wear": open_shop()
		elif mode != "title": enter("field")


func setup_key(event: InputEventKey) -> void:
	var key: int = event.keycode
	var side := 1 if key in [KEY_RIGHT, KEY_D] else -1 if key in [KEY_LEFT, KEY_A] else 0
	if side and focus < 4:
		var next := posmod(focus + side, 4)
		if event.shift_pressed:
			var hero: int = order[focus]
			order[focus] = order[next]
			order[next] = hero
		focus = next
	elif side: focus = 9 - focus
	elif key in [KEY_DOWN, KEY_S, KEY_UP, KEY_W]: focus = 4 if focus < 4 else 0
	elif key == KEY_ESCAPE: open_title()
	elif key in [KEY_ENTER, KEY_SPACE, KEY_E]:
		if focus == 4: begin_journey()
		elif focus == 5: open_title()
		else:
			editing = names[order[focus]]
			typing = true
	notice = ""


func type(event: InputEventKey) -> void:
	var hero: int = order[focus]
	if event.keycode in [KEY_ENTER, KEY_TAB]:
		var clean := editing.strip_edges()
		if clean: names[hero] = clean
		typing = false
	elif event.keycode == KEY_ESCAPE: typing = false
	elif event.keycode == KEY_BACKSPACE: editing = editing.left(-1)
	elif event.unicode >= 32 and event.unicode != 127 and char(event.unicode) not in ['"', "\\"]:
		var longer := editing + char(event.unicode)
		if longer.length() <= 12 and longer.to_utf8_buffer().size() < 24: editing = longer
