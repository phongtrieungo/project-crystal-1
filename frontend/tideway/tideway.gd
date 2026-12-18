extends "res://island.gd"

const NAMES := ["", "Lantern Ford", "Reedwood", "Echo Cave", "Kite Harbor", "Glass Sea",
	"Ash Island", "Bellmarket", "Sunken Kiln", "Moon Island", "Tidecross", "Brine Vault",
	"Reef Island", "Rain Shrine", "Storm Spire", "Dawn Beacon"]
# Display destinations and exit IDs. Eligibility and outcomes come from the core.
const EXITS := [[], [[1,2]], [[2,1],[3,3],[5,4]], [[4,2]], [[6,2],[7,5]],
	[[8,4],[9,6],[15,9],[21,12],[25,14]], [[10,5],[11,7]], [[12,6],[13,8]], [[14,7]],
	[[16,5],[17,10]], [[18,9],[19,11]], [[20,10]], [[22,5],[23,13]], [[24,12]], [[26,5],[27,15]], []]
const LOCAL := {1:["Take the pass",13], 3:["Focus the lens",14], 4:["Claim the skiff",6],
	8:["Stoke the kiln",15], 11:["Thaw the pearl",16], 13:["Pray at the shrine",17], 15:["Light the beacon",18]}
const FAIL := {5:"Finish the encounter first.", 17:"You cannot do that here.", 19:"The rod is already equipped.",
	22:"No charges left. Attack or wait.", 24:"Claim your skiff before sailing.", 25:"You already own the skiff.",
	26:"Win the spire seal first.", 27:"Neri must be a Spark to train and a Conductor to equip the rod.",
	28:"Already cleared. No second reward.", 29:"The beacon is already burning.",
	30:"Collect the pass at Lantern Ford.", 31:"Find the lens in Echo Cave.", 32:"Bring an ember from the Sunken Kiln.",
	33:"Find the pearl in Brine Vault."}
const EVENTS := {2:"The guards awake.", 3:"Hit!", 4:"Victory!", 9:"Rod equipped.", 13:"Coins gained.",
	17:"Miss! That guard has fallen.", 18:"Redirected!", 20:"Skiff acquired.", 22:"Neri became a Conductor.",
	23:"Charge spent.", 24:"Turn passed.", 25:"Seal awarded.", 26:"The islands shine again.",
	28:"Pass received.", 29:"Lens found.", 30:"Ember lit.", 31:"Pearl recovered.", 32:"Blessing received."}
const PAD := {JOY_BUTTON_DPAD_UP:KEY_UP, JOY_BUTTON_DPAD_DOWN:KEY_DOWN, JOY_BUTTON_A:KEY_ENTER,
	JOY_BUTTON_X:KEY_F5, JOY_BUTTON_Y:KEY_F9, JOY_BUTTON_LEFT_SHOULDER:KEY_Q,
	JOY_BUTTON_RIGHT_SHOULDER:KEY_T, JOY_BUTTON_START:KEY_ESCAPE}
var profile := 1
var cursor := 0
var choices: Array = []
var message := ""
var title_screen := true
var reduced := false
var overlay: Control
var slot_root := "user://"
var actions_taken := 0
var last_line := ""
var driver: RefCounted


func _ready() -> void:
	build_stage()
	overlay = preload("res://hud.gd").new()
	add_child(overlay)
	menu()
	if OS.get_environment("CRYSTAL_DESKTOP_TEST") != "":
		driver = preload("res://driver.gd").new()
		driver.call_deferred("run", self, OS.get_environment("CRYSTAL_DESKTOP_TEST"))


func _process(delta: float) -> void:
	if not reduced:
		animate_water(delta)


func _unhandled_key_input(_event: InputEvent) -> void:
	pass


func _input(event: InputEvent) -> void:
	if not event.is_pressed() or event.is_echo():
		return
	var key := 0
	if event is InputEventKey:
		key = event.keycode
	elif event is InputEventJoypadButton:
		key = PAD.get(event.button_index, 0)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		var index: int = overlay.call("choice_at", event.position)
		if index >= 0 and index < choices.size():
			cursor = index
			key = KEY_ENTER
	match key:
		KEY_UP, KEY_W: cursor = posmod(cursor - 1, choices.size())
		KEY_DOWN, KEY_S: cursor = (cursor + 1) % choices.size()
		KEY_ENTER, KEY_SPACE: choose(choices[cursor][1])
		KEY_F5:
			if not title_screen: choose("save")
		KEY_F9:
			if not title_screen: choose("resume")
		KEY_Q:
			reduced = not reduced
			sun_light.shadow_enabled = not reduced
			world_env.environment.fog_enabled = not reduced
		KEY_T: text_scale_index = 1 - text_scale_index
		KEY_ESCAPE:
			if title_screen and not last_state.is_empty():
				title_screen = false
				refresh()
			else: menu()
	overlay.queue_redraw()


func menu() -> void:
	title_screen = true
	cursor = 0
	choices = [["New • Classic", "start 1"], ["New • Enhanced", "start 2"],
		["Resume • Classic", "load 1"], ["Resume • Enhanced", "load 2"], ["Quit", "quit"]]
	message = "Choose a journey. Save in the field to continue later."
	show_place(1, false, false, -1)


func native(line: String) -> Dictionary:
	var raw: Variant = ClassDB.class_call_static(&"CrystalFrontendBridge", &"dispatch_line", line)
	var data: Dictionary = JSON.parse_string(str(raw))
	if data.has("error"):
		push_error(str(data))
		get_tree().quit(1)
	return data


func digest(bytes: PackedByteArray) -> PackedByteArray:
	var context := HashingContext.new()
	context.start(HashingContext.HASH_SHA256)
	context.update(bytes)
	return context.finish()


func save_slot() -> bool:
	var bytes: PackedByteArray = str(last_state.bytes).hex_decode()
	if bytes.size() != 260:
		return false
	var path := slot_root.path_join("tideway-v1-%d.checkpoint" % profile)
	var file := FileAccess.open(path + ".tmp", FileAccess.WRITE)
	if not file:
		return false
	file.store_buffer("CRYSTAL1".to_ascii_buffer() + digest(bytes) + bytes)
	file.flush()
	var ok := file.get_error() == OK
	file.close()
	if not ok: return false
	if FileAccess.file_exists(path) and not read_slot(path).is_empty():
		if DirAccess.copy_absolute(path, path + ".previous") != OK: return false
	return DirAccess.rename_absolute(path + ".tmp", path) == OK


func read_slot(path: String) -> PackedByteArray:
	var file := FileAccess.open(path, FileAccess.READ)
	if not file or file.get_length() != 300 or file.get_buffer(8).get_string_from_ascii() != "CRYSTAL1":
		return PackedByteArray()
	var checksum := file.get_buffer(32)
	var bytes := file.get_buffer(260)
	return bytes if digest(bytes) == checksum else PackedByteArray()


func resume_slot(which: int) -> bool:
	var path := slot_root.path_join("tideway-v1-%d.checkpoint" % which)
	for suffix: String in ["", ".previous"]:
		var bytes := read_slot(path + suffix)
		if bytes.is_empty(): continue
		var result := native("resume %d %s" % [which, bytes.hex_encode()])
		if result.status == 0:
			last_state = result
			profile = which
			message = "Journey restored." if suffix == "" else "Recovered the previous save."
			return true
		if result.status != 10: break
	message = "No compatible save for this profile."
	return false


func choose(line: String) -> void:
	if line == "quit":
		get_tree().quit()
		return
	if line == "menu":
		menu()
		return
	if line == "save":
		if last_state.battle:
			message = "Finish the battle before saving."
			return
		if not save_slot():
			message = "Save failed. Check available storage."
			return
		last_state.events = []
		last_state.status = 0
		message = "Journey saved • " + NAMES[int(last_state.place)]
	elif line == "resume" or line.begins_with("load "):
		if not resume_slot(profile if line == "resume" else int(line.right(1))): return
		title_screen = false
	else:
		if line.begins_with("start "):
			profile = int(line.right(1))
			title_screen = false
		last_state = native(line)
		var feedback := PackedStringArray()
		for event: Array in last_state.events:
			var kind := int(event[0])
			if kind == 19: feedback.append("Arrived at " + NAMES[int(last_state.place)] + ".")
			elif kind == 13: feedback.append("+%d coins." % int(event[3]))
			elif EVENTS.has(kind): feedback.append(EVENTS[kind])
		message = FAIL.get(int(last_state.status), " ".join(feedback))
	actions_taken += 1
	last_line = line
	refresh()


func refresh() -> void:
	var place := int(last_state.place)
	var fighting := bool(last_state.battle)
	choices = []
	if last_state.ended:
		choices = [["Return to title", "menu"], ["Inspect the flame", "action 18"]]
	elif fighting:
		choices = [["Strike • Guard II", "battle 1 1"], ["Strike • Guard I", "battle 1 0"]]
		if last_state.actor == 1: choices.append(["Cast • Guard II", "battle 2 1"])
		choices.append(["Wait", "battle 5 0"])
	else:
		if LOCAL.has(place): choices.append([LOCAL[place][0], "action %d" % LOCAL[place][1]])
		if place == 14:
			choices.append_array([["Promote Neri", "action 9"], ["Equip the rod", "action 10"], ["Challenge guards", "action 11"]])
		for edge: Array in EXITS[place]:
			var sea: bool = place == 5 or edge[1] == 5
			choices.append([("Sail to " if sea else "Go to ") + NAMES[edge[1]], "travel %d %d" % [7 if sea else 12, edge[0]]])
	cursor = 0
	if last_line in ["action 13","action 14","action 15","action 16","action 17","action 9"] and last_state.status == 0:
		cursor = 1
	if last_line in ["action 6","action 10"] and last_state.status == 0:
		cursor = 2
	show_place(place, fighting, bool(last_state.ended), int(last_state.actor))
	overlay.queue_redraw()


func objective() -> String:
	if title_screen: return "Carry the light across the Glass Sea."
	if last_state.ended: return "The beacon burns. Your voyage is complete."
	if last_state.battle: return "Defeat Guard II. Guard I has already fallen."
	var flags := int(last_state.flags)
	for hint: Array in [[1,"Take the pass at Lantern Ford."], [4,"Find Echo Cave through Reedwood."],
			[2,"Claim the skiff at Kite Harbor."], [8,"Sail to Ash Island. Cross Bellmarket to the kiln."],
			[16,"Sail to Moon Island. Cross Tidecross to the vault."],
			[32,"Train at Storm Spire and defeat its guards."]]:
		if (flags & int(hint[0])) == 0: return hint[1]
	return "Light Dawn Beacon beyond Storm Spire."
