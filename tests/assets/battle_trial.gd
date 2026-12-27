# A02-S03 · play a recorded core fight on the Reedwood set, or explore each pose by key.
extends "res://field.gd"

const BattleActor := preload("res://battle_actor.gd")
const NAMES := ["ira", "neri", "toma", "vale"]
var cast: Dictionary = preload("res://battle_cast.gd").DATA
var fight: Dictionary
var heroes: Array = []
var foe: Sprite3D
var foe_home := Vector3.ZERO
var shake := 0.0
var fade := 1.0
var caption := Label.new()
var help := Label.new()
var requests := 0
var log_rows: Array = []
var picked := 0
var playing := true


func dispatch(line: String) -> Dictionary:
	requests += 1
	return super.dispatch(line)


func _ready() -> void:
	super._ready()
	set_process(false)
	fight = JSON.parse_string(FileAccess.get_file_as_string("res://fight.json"))
	# Pose keys must not reach the field underneath.
	set_process_unhandled_key_input("--play" in OS.get_cmdline_user_args())
	panel.hide()
	stage()
	run.call_deferred()


func stage() -> void:
	last_state = dispatch("load 1 " + str(fight.field))
	view_key = ""
	sync_field(true)
	for actor in actors: actor.hide()
	for node: Sprite3D in foes: node.hide()
	var right := Vector3(1, 0, -1).normalized()
	var down := Vector3(1, 0, 1).normalized()
	var middle := Vector3(13.5, 0, 19.5)
	# Three screen pixels per source pixel, close enough to read a face.
	town_camera.size = 7.5
	# Frame the fight itself. The field camera would clamp to the map corner.
	var focus := middle - right * 0.45 - down * 0.45 + Vector3.UP * 0.5
	town_camera.position = focus + (down * cos(deg_to_rad(40.0)) + Vector3.UP * sin(deg_to_rad(40.0))) * 32
	town_camera.look_at(focus)
	scenery.advance(0, [middle], true, true)
	for i in 4:
		var hero := BattleActor.new()
		island.add_child(hero)
		hero.setup(cast, "battle." + NAMES[i], -right)
		hero.home = middle + right * (0.3 + i * 0.88) + down * (i * 1.16 - 2.15)
		hero.position = hero.home
		hero.sprite.position = town_camera.global_basis.z * 2.0
		hero.sprite.render_priority = 10 + i
		add_shadow_disc(hero, Vector3(0, 0.02, 0), 0.36)
		heroes.append(hero)
	foe_home = middle - right * 2.9 - down * 0.5 + Vector3.UP * 0.8
	foe = add_billboard(island, foe_home, make_enemy_texture(1), 0.12)
	for item: Label in [caption, help]:
		add_child(item)
		item.add_theme_color_override("font_outline_color", Color("0e2130"))
		item.add_theme_constant_override("outline_size", 10)
	caption.position = Vector2(0, 40)
	caption.size.x = 1280
	caption.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	caption.add_theme_font_size_override("font_size", 28)
	help.position = Vector2(30, 660)
	help.add_theme_font_size_override("font_size", 18)


func tick(delta: float) -> void:
	for hero in heroes: hero.advance(delta)
	shake = maxf(0, shake - delta)
	if fight.get("won", false): fade = maxf(0, fade - delta * 2)
	var offset := sin(shake * 70) * 0.12 * float(shake > 0) if motion_mode != "reduced" else 0.0
	foe.position = foe_home + Vector3(offset, 0, -offset)
	foe.modulate = Color(1, 1, 1, fade).lerp(Color(1.8, 1.8, 1.8, fade), clampf(shake * 3, 0, 0.7))


func reset() -> void:
	fade = 1
	shake = 0
	fight.won = false
	for hero in heroes:
		hero.reduced = motion_mode == "reduced"
		hero.play("ready")


# Consume events in their recorded order. Each action ends before the next one starts.
func perform(step: Dictionary, mode: String, folder := "") -> bool:
	for event: Dictionary in step.events:
		var kind: String = event.keys()[0]
		if not BattleActor.known(kind):
			push_error("unmapped battle event " + kind)
			return false
		var clip: String = BattleActor.CUES[kind]
		var who := NAMES.find(str(step.get("actor", "")).to_lower())
		caption.text = str(event.get("text", step.text))
		log_rows.append([step.index, kind, clip])
		if kind == "victory":
			fight.won = true
			for hero in heroes: hero.play("victory")
			for i in 40: await frame(mode)
			if folder:
				await capture_png(folder.path_join("victory.png"))
			continue
		if clip.is_empty(): continue
		if kind in ["hurt", "down"]: who = NAMES.find(str(event[kind]).to_lower())
		var hero: Node3D = heroes[who]
		var cues: Array = []
		var on_contact := func(_c: String) -> void:
			cues.append("contact")
			if clip == "attack" or kind == "spell_hit": shake = 0.3
		var on_done := func(_c: String) -> void: cues.append("finished")
		hero.contact.connect(on_contact)
		hero.finished.connect(on_done)
		hero.play(clip)
		if mode == "skip": hero.skip()
		var frames := 0
		while "finished" not in cues:
			await frame(mode)
			frames += 1
			if folder and "contact" in cues and FileAccess.file_exists(folder.path_join("%s-%s.png" % [NAMES[who], clip])) == false:
				await capture_png(folder.path_join("%s-%s.png" % [NAMES[who], clip]))
			if frames > 600:
				push_error("action never finished")
				return false
		hero.contact.disconnect(on_contact)
		hero.finished.disconnect(on_done)
		if cues != ["contact", "finished"]:
			push_error("cues repeated or reordered %s" % [cues])
			return false
		if mode == "play": for i in 20: await frame(mode)
	return true


func frame(mode: String) -> void:
	if mode == "play":
		await get_tree().process_frame
		tick(get_process_delta_time())
	else:
		tick(1.0 / 60)
		if mode == "full": await get_tree().process_frame


func run() -> void:
	var args := OS.get_cmdline_user_args()
	if "--play" in args:
		help.text = "Enter   Replay the fight        1 to 4   Hero        A Attack   C Cast   H Hurt   F Fall   V Victory   X Ready        R   Reduced motion        Esc   Quit"
		await show_fight()
		return
	requests = 0
	var out := {}
	for mode: String in ["full", "reduced", "skip"]:
		motion_mode = "reduced" if mode == "reduced" else "full"
		log_rows = []
		reset()
		var seen := {}
		for step: Dictionary in fight.steps + fight.extra:
			if not await perform(step, mode, args[0] if mode == "full" and args[0] != "-" else ""):
				get_tree().quit(1)
				return
		out[mode] = log_rows
	# Every exposure of every clip must draw, and reduced motion must hold still.
	for hero in heroes:
		for clip: String in cast.clips:
			for reduced: bool in [false, true]:
				hero.reduced = reduced
				hero.play(clip)
				var shown := {}
				var places := {}
				var steps := int(hero.length(clip) * 240) - 1
				for i in steps:
					shown[hero.column] = true
					places[hero.position] = true
					hero.advance(1.0 / 240)
				var want: int = 1 if reduced else cast.clips[clip].ms.size()
				if shown.size() != want or (reduced and places.size() != 1):
					push_error("%s %s shows %d of %d" % [hero.name, clip, shown.size(), want])
					get_tree().quit(1)
					return
	print("A02-S03 ", JSON.stringify({"requests": requests, "logs": out}))
	get_tree().quit()


func show_fight() -> void:
	playing = true
	reset()
	for step: Dictionary in fight.steps:
		await perform(step, "play")
		if not playing: return
	for i in 150: await frame("play")
	caption.text = "Press Enter to watch again, or try a pose."
	playing = false
	reset()


func _process(_delta: float) -> void:
	pass


func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo: return
	var key: int = event.keycode
	if key == KEY_ESCAPE: get_tree().quit()
	elif key == KEY_R:
		motion_mode = "full" if motion_mode == "reduced" else "reduced"
		for hero in heroes: hero.reduced = motion_mode == "reduced"
		caption.text = "Reduced motion" if motion_mode == "reduced" else "Full motion"
	elif playing: return
	elif key in [KEY_ENTER, KEY_SPACE]: show_fight()
	elif key >= KEY_1 and key <= KEY_4:
		picked = key - KEY_1
		caption.text = NAMES[picked].capitalize()
	else:
		var clip: String = {KEY_A: "attack", KEY_C: "cast", KEY_H: "hurt", KEY_F: "fallen", KEY_V: "victory", KEY_X: "ready"}.get(key, "")
		if clip:
			caption.text = "%s   •   %s" % [NAMES[picked].capitalize(), clip]
			heroes[picked].play(clip)


func _physics_process(delta: float) -> void:
	if not playing and heroes: tick(delta)
