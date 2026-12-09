extends Node3D

const PLACES := {
	1: "town:0,0",
	2: "town:1,0",
	3: "shop:0,0",
	4: "trail:0,0",
	5: "trail:1,0",
	6: "trail:2,0",
	7: "trail:3,0",
	8: "lookout:0,0",
	9: "far_bank:0,0",
}
const CLASSES := {
	1: "warden",
	2: "spark",
	3: "ranger",
	4: "medic",
	5: "skiffhand",
	6: "lanternist",
}
const CLASS_IDS := {
	"warden": 1,
	"spark": 2,
	"ranger": 3,
	"medic": 4,
	"skiffhand": 5,
	"lanternist": 6,
}
const DIRECTIONS := {"north": 1, "east": 2, "south": 3, "west": 4}
const ACTORS := {"keeper": 1, "vendor": 2}
const ITEMS := {"reed_blade": 1, "iron_lantern": 2}
const ITEM_NAMES := {1: "reed_blade", 2: "iron_lantern", 3: "tonic"}
const TARGETS := {"mote": 1, "wisp": 2, "guardian": 3}
const TARGET_NAMES := {1: "mote", 2: "wisp", 3: "guardian"}
const STATUS_CODES := {
	0: "ok",
	5: "invalid_command",
	14: "party_size",
	15: "invalid_member",
	16: "blocked",
	17: "unreachable",
	18: "insufficient_funds",
	19: "item_unavailable",
	20: "out_of_turn",
	21: "invalid_target",
	22: "no_charges",
	23: "crossing_locked",
}

const KEY_MOVES := {
	KEY_W: "north",
	KEY_UP: "north",
	KEY_D: "east",
	KEY_RIGHT: "east",
	KEY_S: "south",
	KEY_DOWN: "south",
	KEY_A: "west",
	KEY_LEFT: "west",
}

const TEXT_SCALES := [1.0, 1.25, 1.5]

var place_positions: Dictionary = {}
var last_state: Dictionary = {}
var showcase_trace: Array[Dictionary] = []

var quality_mode: String = "standard"
var motion_mode: String = "full"
var lighting_mode: String = "daylight"
var text_scale_index: int = 0
var elapsed_time: float = 0.0

var town_root: Node3D
var battle_root: Node3D
var town_camera: Camera3D
var battle_camera: Camera3D
var sun_light: DirectionalLight3D
var world_env: WorldEnvironment
var lantern_lights: Array[OmniLight3D] = []

var party_leader: Sprite3D
var party_leader_shadow: MeshInstance3D
var keeper_sprite: Sprite3D
var vendor_sprite: Sprite3D
var doorway_mesh: MeshInstance3D

var battle_party_sprites: Array[Sprite3D] = []
var battle_active_marker: MeshInstance3D
var battle_enemy_sprite: Sprite3D
var battle_target_ring: MeshInstance3D

var hud_panel: ColorRect
var hud_title: Label
var hud_body: Label
var hud_controls: Label
var battle_banner: ColorRect
var battle_banner_label: Label


func _ready() -> void:
	load_tile_map()
	build_lighting_and_cameras()
	build_town_scene()
	build_battle_scene()
	build_hud()
	apply_visual_settings(quality_mode, motion_mode)
	apply_lighting(lighting_mode)

	var args := OS.get_cmdline_user_args()
	var steps_idx := args.find("--ph2-steps")
	if steps_idx >= 0:
		call_deferred("run_ph2_steps", args[steps_idx + 1], args[args.find("--ph2-out") + 1])
		return

	if not init_default_session():
		get_tree().quit(1)
		return

	if "--scripted-showcase" in args:
		call_deferred("run_scripted_showcase")


func _process(delta: float) -> void:
	if motion_mode == "reduced":
		return
	elapsed_time += delta
	var bob := sin(elapsed_time * 3.0) * 0.035
	if party_leader != null:
		party_leader.position.y = 0.54 + bob
	if battle_enemy_sprite != null and battle_root.visible:
		battle_enemy_sprite.position.y = 0.78 + sin(elapsed_time * 3.6) * 0.05
	for light in lantern_lights:
		if light.visible:
			var base_energy := 2.4 if lighting_mode == "night" else 0.9
			light.light_energy = base_energy + sin(elapsed_time * 5.0) * 0.12


func _unhandled_key_input(event: InputEvent) -> void:
	if not (event is InputEventKey):
		return
	var key_event := event as InputEventKey
	if not key_event.pressed or key_event.echo:
		return

	var code := key_event.physical_keycode
	if code == KEY_Q:
		apply_visual_settings("low" if quality_mode == "standard" else "standard", motion_mode)
		update_hud()
		return
	if code == KEY_M:
		apply_visual_settings(quality_mode, "reduced" if motion_mode == "full" else "full")
		update_hud()
		return
	if code == KEY_L:
		apply_lighting("night" if lighting_mode == "daylight" else "daylight")
		update_hud()
		return
	if code == KEY_EQUAL or code == KEY_KP_ADD:
		text_scale_index = mini(text_scale_index + 1, TEXT_SCALES.size() - 1)
		apply_text_scale()
		update_hud()
		return
	if code == KEY_MINUS or code == KEY_KP_SUBTRACT:
		text_scale_index = maxi(text_scale_index - 1, 0)
		apply_text_scale()
		update_hud()
		return

	if KEY_MOVES.has(code):
		var response := dispatch_move(KEY_MOVES[code])
		record_showcase_step("move:" + KEY_MOVES[code], response)
		return
	if code == KEY_E or code == KEY_ENTER:
		var place_id: int = int(last_state.get("place", 1))
		var target := "vendor" if place_id == 3 else "keeper"
		var response := dispatch_interact(target)
		record_showcase_step("interact:" + target, response)
		return
	if code == KEY_SPACE or code == KEY_1:
		var active_name := get_active_actor_name()
		var target_name := get_active_target_name()
		var response := dispatch_battle("attack", active_name, target_name)
		record_showcase_step("attack:" + active_name + ":" + target_name, response)
		return
	if code == KEY_2:
		var active_name := get_active_actor_name()
		var target_name := get_active_target_name()
		var response := dispatch_battle("cast", active_name, target_name)
		record_showcase_step("cast:" + active_name + ":" + target_name, response)
		return
	if code == KEY_3:
		var active_name := get_active_actor_name()
		var response := dispatch_battle("use_item", active_name, "Ira")
		record_showcase_step("tonic:" + active_name, response)
		return
	if code == KEY_4:
		var active_name := get_active_actor_name()
		var response := dispatch_battle("flee", active_name, "")
		record_showcase_step("flee:" + active_name, response)


func load_tile_map() -> void:
	var text := FileAccess.get_file_as_string("res://tile_map.json")
	var parsed: Variant = JSON.parse_string(text)
	if parsed is Dictionary and parsed.has("places"):
		var places_dict: Dictionary = parsed["places"]
		for key in places_dict.keys():
			var entry: Dictionary = places_dict[key]
			var coords: Array = entry["pos"]
			place_positions[int(key)] = Vector3(float(coords[0]), float(coords[1]), float(coords[2]))


func bridge_call(line: String) -> Dictionary:
	var raw: Variant = ClassDB.class_call_static(&"CrystalFrontendBridge", &"dispatch_line", line)
	var parsed: Variant = JSON.parse_string(str(raw))
	if not (parsed is Dictionary) or not parsed.has("status"):
		push_error("CrystalFrontendBridge invalid response: " + str(raw))
		return {}
	last_state = parsed
	sync_scene_from_state(parsed)
	return parsed


func init_default_session() -> bool:
	var r0 := bridge_call("reset 7 1")
	if r0.is_empty() or int(r0["status"]) != 0:
		return false
	var r1 := bridge_call("create_party Ira:1,Neri:2,Toma:3,Vale:4")
	if r1.is_empty() or int(r1["status"]) != 0:
		return false
	record_showcase_step("init", r1)
	return true


func dispatch_move(direction: String) -> Dictionary:
	return bridge_call("move %d" % int(DIRECTIONS.get(direction, 0)))


func dispatch_interact(target: String) -> Dictionary:
	return bridge_call("interact %d" % int(ACTORS.get(target, 0)))


func dispatch_buy(item: String) -> Dictionary:
	return bridge_call("buy %d" % int(ITEMS.get(item, 0)))


func dispatch_equip(actor_name: String, item: String) -> Dictionary:
	return bridge_call("equip %d %d" % [find_actor_slot(actor_name), int(ITEMS.get(item, 0))])


func dispatch_battle(op: String, actor_name: String, target_name: String) -> Dictionary:
	var actor_slot := find_actor_slot(actor_name)
	var kind := 1
	var target_id := 0
	if op == "attack":
		kind = 1
		target_id = int(TARGETS.get(target_name, 0))
	elif op == "cast":
		kind = 2
		target_id = int(TARGETS.get(target_name, 0))
	elif op == "use_item":
		kind = 3
		target_id = find_actor_slot(target_name)
	else:
		kind = 4
		target_id = 0
	return bridge_call("battle %d %d %d" % [kind, actor_slot, target_id])


func find_actor_slot(actor_name: String) -> int:
	var party: Array = last_state.get("party", [])
	for idx in range(party.size()):
		if str(party[idx][0]) == actor_name:
			return idx
	return party.size()


func get_active_actor_name() -> String:
	var party: Array = last_state.get("party", [])
	var battle: Dictionary = last_state.get("battle", {})
	var slot := int(battle.get("active_slot", 0))
	if slot >= 0 and slot < party.size():
		return str(party[slot][0])
	return "Ira"


func get_active_target_name() -> String:
	var battle: Dictionary = last_state.get("battle", {})
	var target_id := int(battle.get("target", 0))
	return str(TARGET_NAMES.get(target_id, "mote"))


func project_step_result(raw: Dictionary) -> Dictionary:
	var status_int := int(raw.get("status", 1))
	var code := str(STATUS_CODES.get(status_int, "invalid_command"))
	var projected_events: Array = []
	var party: Array = raw.get("party", [])
	var battle: Dictionary = raw.get("battle", {})
	var target_hp := int(battle.get("target_hp", 0))

	for ev in raw.get("events", []):
		var kind := int(ev[0])
		var subject := int(ev[1])
		var value := int(ev[2])
		match kind:
			1:
				projected_events.append({"moved": PLACES[subject]})
			2:
				projected_events.append({"encounter": [TARGET_NAMES[subject]]})
			3:
				projected_events.append({"hit": [TARGET_NAMES[subject], value, target_hp]})
			4:
				projected_events.append({"victory": "lookout" if subject == 3 else "trail"})
			5:
				var names: Array = []
				for member in party:
					names.append(str(member[0]))
				projected_events.append({"party_created": names})
			6:
				projected_events.append({"dialogue": "tide_notice" if subject == 1 else "tide_released"})
			7:
				projected_events.append({"shop_opened": "vendor"})
			8:
				projected_events.append({"purchased": [ITEM_NAMES[subject], value]})
			9:
				projected_events.append({"equipped": [str(party[subject][0]), ITEM_NAMES[value]]})
			10:
				projected_events.append({"spell_hit": [TARGET_NAMES[subject], value, target_hp]})
			11:
				projected_events.append({"item_used": ["tonic", str(party[value][0])]})
			12:
				projected_events.append({"fled": value != 0})
			13:
				projected_events.append({"coins_awarded": value})
			14:
				projected_events.append({"guardian_defeated": value != 0})
			15:
				projected_events.append({"crossing_open": value != 0})
			16:
				projected_events.append({"crossed": value != 0})
	return {"code": code, "events": projected_events}


func project_inspect(raw: Dictionary, groups: Array) -> Dictionary:
	var party_arr: Array = []
	var raw_party: Array = raw.get("party", [])
	for m in raw_party:
		party_arr.append([str(m[0]), CLASSES[int(m[1])], int(m[2]), int(m[3]), int(m[4])])

	var town: Dictionary = raw.get("town", {})
	var items_dict: Dictionary = {}
	if int(raw.get("tonics", 0)) > 0:
		items_dict["tonic"] = int(raw["tonics"])
	if int(town.get("reed_blades", 0)) > 0:
		items_dict["reed_blade"] = int(town["reed_blades"])
	if int(town.get("iron_lanterns", 0)) > 0:
		items_dict["iron_lantern"] = int(town["iron_lanterns"])

	var equip_dict: Dictionary = {}
	var raw_equip: Array = town.get("equipment", [])
	for idx in range(mini(raw_equip.size(), raw_party.size())):
		var item_id := int(raw_equip[idx])
		if item_id != 0:
			equip_dict[str(raw_party[idx][0])] = ITEM_NAMES[item_id]

	var battle: Dictionary = raw.get("battle", {})
	var battle_proj: Variant = null
	var target_id := int(battle.get("target", 0))
	if target_id != 0:
		var active_slot := int(battle.get("active_slot", 0))
		battle_proj = {
			"active": str(raw_party[active_slot][0]),
			"targets": {TARGET_NAMES[target_id]: int(battle.get("target_hp", 0))},
		}

	var quest: Dictionary = raw.get("quest", {})
	var full_state := {
		"party": party_arr,
		"resources": {
			"coins": int(raw.get("coins", 0)),
			"items": items_dict,
			"equipment": equip_dict,
		},
		"place": PLACES[int(raw.get("place", 1))],
		"rng": int(raw.get("rng", 0)),
		"profile": "Classic@1" if int(raw.get("profile", 1)) == 1 else "Unknown",
		"pack": "lantern-ford@1",
		"battle": battle_proj,
		"flags": {
			"guardian_defeated": int(quest.get("guardian_defeated", 0)) != 0,
			"crossing_open": int(quest.get("crossing_open", 0)) != 0,
			"quest_rewarded": int(quest.get("quest_rewarded", 0)) != 0,
			"crossed": int(quest.get("crossed", 0)) != 0,
		},
	}

	var out_state: Dictionary = {}
	for group in groups:
		out_state[str(group)] = full_state[str(group)]
	return {"code": "ok", "events": [], "state": out_state}


func run_ph2_steps(in_path: String, out_path: String) -> void:
	var payload: Variant = JSON.parse_string(FileAccess.get_file_as_string(in_path))
	if not (payload is Dictionary) or not payload.has("steps"):
		push_error("Invalid PH2 steps file: " + in_path)
		get_tree().quit(1)
		return

	var results: Array = []
	for step_item in payload["steps"]:
		var op := str(step_item["op"])
		var args: Dictionary = step_item.get("args", {})
		match op:
			"reset":
				var seed_val := int(args.get("seed", 7))
				var profile_id := 1 if str(args.get("profile", "Classic@1")) == "Classic@1" else 0
				var raw := bridge_call("reset %d %d" % [seed_val, profile_id])
				if raw.is_empty():
					get_tree().quit(1)
					return
				results.append({"code": "ok" if int(raw["status"]) == 0 else "invalid_command", "events": []})
			"load":
				results.append({"code": "ok", "events": []})
			"visual":
				var q := str(args.get("quality", "standard"))
				var m := str(args.get("motion", "full"))
				apply_visual_settings(q, m)
				results.append({"code": "ok", "events": []})
			"create_party":
				var parts: PackedStringArray = []
				for member in args.get("members", []):
					var m_name := str(member[0])
					var m_class := int(CLASS_IDS.get(str(member[1]), 0))
					parts.append("%s:%d" % [m_name, m_class])
				var raw := bridge_call("create_party " + ",".join(parts))
				results.append(project_step_result(raw))
			"move":
				var raw := dispatch_move(str(args.get("direction", "")))
				results.append(project_step_result(raw))
			"interact":
				var raw := dispatch_interact(str(args.get("target", "")))
				results.append(project_step_result(raw))
			"buy":
				var raw := dispatch_buy(str(args.get("item", "")))
				results.append(project_step_result(raw))
			"equip":
				var raw := dispatch_equip(str(args.get("actor", "")), str(args.get("item", "")))
				results.append(project_step_result(raw))
			"attack", "cast", "use_item", "flee":
				var target_key := "target"
				var raw := dispatch_battle(op, str(args.get("actor", "")), str(args.get(target_key, "")))
				results.append(project_step_result(raw))
			"inspect":
				var raw := bridge_call("inspect")
				results.append(project_inspect(raw, args.get("groups", [])))
			_:
				push_error("Unsupported PH2 frontend op: " + op)
				get_tree().quit(1)
				return

	var out_file := FileAccess.open(out_path, FileAccess.WRITE)
	if out_file == null:
		push_error("Cannot open PH2 output file: " + out_path)
		get_tree().quit(1)
		return
	out_file.store_string(JSON.stringify(results))
	out_file.close()
	get_tree().quit(0)


func record_showcase_step(label: String, response: Dictionary) -> void:
	if response.is_empty():
		return
	var battle: Dictionary = response.get("battle", {})
	showcase_trace.append({
		"action": label,
		"status": int(response.get("status", -1)),
		"tick": int(response.get("tick", 0)),
		"place": PLACES.get(int(response.get("place", 1)), "unknown"),
		"battle_target": TARGET_NAMES.get(int(battle.get("target", 0)), ""),
		"battle_hp": int(battle.get("target_hp", 0)),
		"rng": int(response.get("rng", 0)),
		"quality": quality_mode,
		"motion": motion_mode,
		"lighting": lighting_mode,
		"text_scale": TEXT_SCALES[text_scale_index],
	})


func send_key(keycode: Key) -> void:
	var ev := InputEventKey.new()
	ev.physical_keycode = keycode
	ev.pressed = true
	Input.parse_input_event(ev)


func capture_png(path: String) -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	if img.save_png(path) != OK:
		push_error("Failed to save capture: " + path)
		get_tree().quit(1)


func run_scripted_showcase() -> void:
	var args := OS.get_cmdline_user_args()
	var cap_idx := args.find("--capture-dir")
	var cap_dir := args[cap_idx + 1] if cap_idx >= 0 else ""

	# Move to town:1,0 (facing shop doorway and Keeper)
	send_key(KEY_D)
	await get_tree().process_frame
	await get_tree().process_frame
	if cap_dir != "":
		await capture_png(cap_dir.path_join("town_daylight_standard.png"))

	# Toggle to night lighting and capture town doorway + Keeper readability
	send_key(KEY_L)
	await get_tree().process_frame
	if cap_dir != "":
		await capture_png(cap_dir.path_join("town_night_standard.png"))

	# Return to daylight, switch to low quality + reduced motion + scaled text
	send_key(KEY_L)
	send_key(KEY_Q)
	send_key(KEY_M)
	send_key(KEY_EQUAL)
	await get_tree().process_frame
	if cap_dir != "":
		await capture_png(cap_dir.path_join("town_daylight_reduced.png"))

	# Restore standard quality/full motion, enter shop, test blocked north wall, exit, walk to trail Mote encounter
	send_key(KEY_Q)
	send_key(KEY_M)
	send_key(KEY_MINUS)
	send_key(KEY_D)  # shop:0,0
	await get_tree().process_frame
	send_key(KEY_W)  # blocked
	await get_tree().process_frame
	send_key(KEY_A)  # town:1,0
	await get_tree().process_frame
	send_key(KEY_S)  # trail:0,0
	await get_tree().process_frame
	send_key(KEY_D)  # trail:1,0 -> Mote encounter!
	await get_tree().process_frame
	if cap_dir != "":
		await capture_png(cap_dir.path_join("battle_daylight_standard.png"))

	# Attack Mote (Ira deals 4 -> HP 6), switch to night + low/reduced + scaled text, capture battle
	send_key(KEY_SPACE)
	await get_tree().process_frame
	send_key(KEY_L)
	send_key(KEY_Q)
	send_key(KEY_M)
	send_key(KEY_EQUAL)
	await get_tree().process_frame
	if cap_dir != "":
		await capture_png(cap_dir.path_join("battle_night_reduced.png"))

	var metrics := {
		"resolution": [get_viewport().size.x, get_viewport().size.y],
		"fps": Performance.get_monitor(Performance.TIME_FPS),
		"process_ms": Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0,
		"static_memory_bytes": OS.get_static_memory_usage(),
		"static_memory_peak_bytes": OS.get_static_memory_peak_usage(),
		"uptime_ms": Time.get_ticks_msec(),
	}
	print("SHOWCASE_METRICS " + JSON.stringify(metrics))
	print("SHOWCASE_TRACE " + JSON.stringify(showcase_trace))
	get_tree().quit(0)


func apply_visual_settings(quality: String, motion: String) -> void:
	quality_mode = "low" if quality == "low" else "standard"
	motion_mode = "reduced" if motion == "reduced" else "full"

	if sun_light != null:
		sun_light.shadow_enabled = (quality_mode == "standard")
	if world_env != null and world_env.environment != null:
		world_env.environment.fog_enabled = (quality_mode == "standard")
		world_env.environment.glow_enabled = (quality_mode == "standard")
	for light in lantern_lights:
		light.visible = (quality_mode == "standard") or (lighting_mode == "night")
	if motion_mode == "reduced":
		if party_leader != null:
			party_leader.position.y = 0.54
		if battle_enemy_sprite != null:
			battle_enemy_sprite.position.y = 0.78


func apply_lighting(mode: String) -> void:
	lighting_mode = "night" if mode == "night" else "daylight"
	if sun_light == null or world_env == null or world_env.environment == null:
		return
	var env := world_env.environment
	if lighting_mode == "daylight":
		sun_light.light_color = Color("fff3dc")
		sun_light.light_energy = 1.25
		env.ambient_light_color = Color("9ab8d0")
		env.ambient_light_energy = 0.48
		env.fog_light_color = Color("88a6bd")
		for light in lantern_lights:
			light.light_energy = 0.9
			light.visible = (quality_mode == "standard")
	else:
		sun_light.light_color = Color("7ea0d8")
		sun_light.light_energy = 0.28
		env.ambient_light_color = Color("283e5c")
		env.ambient_light_energy = 0.30
		env.fog_light_color = Color("19283d")
		for light in lantern_lights:
			light.light_energy = 2.4
			light.visible = true


func apply_text_scale() -> void:
	if hud_title == null:
		return
	var factor: float = TEXT_SCALES[text_scale_index]
	hud_title.add_theme_font_size_override("font_size", int(round(19.0 * factor)))
	hud_body.add_theme_font_size_override("font_size", int(round(15.0 * factor)))
	hud_controls.add_theme_font_size_override("font_size", int(round(13.0 * factor)))
	battle_banner_label.add_theme_font_size_override("font_size", int(round(20.0 * factor)))
	hud_panel.size = Vector2(minf(920.0 * factor, 1240.0), 106.0 * factor)
	hud_body.position.y = 34.0 * factor
	hud_controls.position.y = 70.0 * factor
	battle_banner.position = Vector2(20.0, hud_panel.position.y + hud_panel.size.y + 10.0)
	battle_banner.size = Vector2(minf(600.0 * factor, 1240.0), 42.0 * factor)


func sync_scene_from_state(state: Dictionary) -> void:
	var place_id := int(state.get("place", 1))
	var target_pos: Vector3 = place_positions.get(place_id, Vector3(-3.0, 0.0, 1.0))
	if party_leader != null:
		party_leader.position = Vector3(target_pos.x, 0.54, target_pos.z)
		party_leader_shadow.position = Vector3(target_pos.x, 0.03, target_pos.z)

	var battle: Dictionary = state.get("battle", {})
	var in_battle := int(battle.get("target", 0)) != 0
	if town_root != null and battle_root != null:
		town_root.visible = not in_battle
		battle_root.visible = in_battle
		if in_battle:
			battle_camera.make_current()
			var active_slot := clampi(int(battle.get("active_slot", 0)), 0, 3)
			if battle_active_marker != null and active_slot < battle_party_sprites.size():
				var p := battle_party_sprites[active_slot].position
				battle_active_marker.position = Vector3(p.x, 0.05, p.z)
			var target_id := int(battle.get("target", 1))
			if battle_enemy_sprite != null:
				battle_enemy_sprite.texture = make_enemy_texture(target_id)
			battle_banner.visible = true
			battle_banner_label.text = "BATTLE  ·  %s (HP %d)  ·  Active: %s" % [
				str(TARGET_NAMES.get(target_id, "mote")).capitalize(),
				int(battle.get("target_hp", 0)),
				get_active_actor_name(),
			]
		else:
			town_camera.make_current()
			battle_banner.visible = false
	update_hud()


func update_hud() -> void:
	if hud_title == null or last_state.is_empty():
		return
	var place_str := str(PLACES.get(int(last_state.get("place", 1)), "town:0,0"))
	var tick := int(last_state.get("tick", 0))
	var coins := int(last_state.get("coins", 0))
	var rng := int(last_state.get("rng", 0))
	hud_title.text = "Lantern Ford  ·  %s  ·  Tick %d  ·  Coins %d  ·  RNG %d" % [place_str, tick, coins, rng]
	var party_parts: PackedStringArray = []
	for m in last_state.get("party", []):
		party_parts.append("%s %dHP" % [str(m[0]), int(m[2])])
	hud_body.text = "Party: %s  |  Quality: %s  Motion: %s  Light: %s  Text: %.2fx" % [
		", ".join(party_parts), quality_mode, motion_mode, lighting_mode, TEXT_SCALES[text_scale_index]
	]
	hud_controls.text = "WASD/Arrows: Move  ·  E: Interact  ·  Space: Attack  ·  Q: Quality  ·  M: Motion  ·  L: Day/Night  ·  +/-: Text"


func build_lighting_and_cameras() -> void:
	sun_light = DirectionalLight3D.new()
	sun_light.rotation_degrees = Vector3(-48.0, -35.0, 0.0)
	sun_light.light_energy = 1.25
	sun_light.shadow_enabled = true
	add_child(sun_light)

	world_env = WorldEnvironment.new()
	var env := Environment.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("9ab8d0")
	env.ambient_light_energy = 0.48
	env.fog_enabled = true
	env.fog_density = 0.014
	env.fog_light_color = Color("88a6bd")
	env.glow_enabled = true
	env.glow_intensity = 0.35
	world_env.environment = env
	add_child(world_env)

	# Orthographic camera at ~45 deg azimuth and ~38 deg elevation (docs/art-direction/hd-2d.md)
	town_camera = Camera3D.new()
	town_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	town_camera.size = 11.5
	town_camera.position = Vector3(6.8, 7.6, 8.6)
	add_child(town_camera)
	town_camera.look_at(Vector3(0.0, 0.4, 1.2))
	town_camera.make_current()

	battle_camera = Camera3D.new()
	battle_camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	battle_camera.size = 8.4
	battle_camera.position = Vector3(5.2, 5.2, 6.8)
	add_child(battle_camera)
	battle_camera.look_at(Vector3(0.0, 0.5, 0.0))


func add_box(parent: Node3D, at: Vector3, size: Vector3, tint: Color, glow := false) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	var mesh := BoxMesh.new()
	mesh.size = size
	node.mesh = mesh
	var mat := StandardMaterial3D.new()
	mat.albedo_color = tint
	mat.roughness = 0.92
	if glow:
		mat.emission_enabled = true
		mat.emission = tint
		mat.emission_energy_multiplier = 0.75
	node.material_override = mat
	node.position = at
	parent.add_child(node)
	return node


func add_shadow_disc(parent: Node3D, at: Vector3, radius := 0.34) -> MeshInstance3D:
	var disc := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = 0.02
	disc.mesh = mesh
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.05, 0.08, 0.12, 0.65)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	disc.material_override = mat
	disc.position = at
	parent.add_child(disc)
	return disc


func add_lantern(parent: Node3D, at: Vector3) -> void:
	add_box(parent, Vector3(at.x, 0.55, at.z), Vector3(0.14, 1.1, 0.14), Color("3c332d"))
	add_box(parent, Vector3(at.x, 1.18, at.z), Vector3(0.28, 0.28, 0.28), Color("ffcf66"), true)
	var light := OmniLight3D.new()
	light.light_color = Color("ffc86b")
	light.light_energy = 0.9
	light.omni_range = 6.5
	light.position = Vector3(at.x, 1.32, at.z)
	parent.add_child(light)
	lantern_lights.append(light)


func make_pixel_texture(rows: Array[String], palette: Dictionary) -> ImageTexture:
	var h := rows.size()
	var w := rows[0].length()
	var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
	img.fill(Color.TRANSPARENT)
	for y in range(h):
		for x in range(w):
			var ch := rows[y].substr(x, 1)
			if palette.has(ch):
				img.set_pixel(x, y, palette[ch])
	return ImageTexture.create_from_image(img)


func make_character_texture(cloak: Color, trim: Color) -> ImageTexture:
	var rows: Array[String] = [
		"....####....",
		"...######...",
		"...#e##e#...",
		"...######...",
		"....####....",
		"..tt####tt..",
		".t########t.",
		".t########t.",
		"..########..",
		"...##..##...",
		"...##..##...",
		"..dd....dd..",
	]
	return make_pixel_texture(rows, {
		"#": cloak,
		"t": trim,
		"e": Color("15212d"),
		"d": Color("2a2320"),
	})


func make_enemy_texture(target_id: int) -> ImageTexture:
	var body := Color("ff6c85") if target_id == 1 else (Color("82d8ff") if target_id == 2 else Color("ffb155"))
	var core := Color("fff2c6")
	var rows: Array[String] = [
		"....####....",
		"..########..",
		".##########.",
		".##e####e##.",
		"###cc##cc###",
		"############",
		"############",
		".##########.",
		"..###..###..",
		".###....###.",
		"..##....##..",
		"............",
	]
	return make_pixel_texture(rows, {
		"#": body,
		"c": core,
		"e": Color("1a1024"),
	})


func add_billboard(parent: Node3D, at: Vector3, tex: ImageTexture, pixel_size := 0.09) -> Sprite3D:
	var sprite := Sprite3D.new()
	sprite.texture = tex
	sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	sprite.pixel_size = pixel_size
	sprite.position = at
	parent.add_child(sprite)
	return sprite


func build_town_scene() -> void:
	town_root = Node3D.new()
	add_child(town_root)

	# Ground, river, cobblestone square, trail
	add_box(town_root, Vector3(1.5, -0.2, 2.0), Vector3(18.0, 0.4, 14.0), Color("466b52"))
	add_box(town_root, Vector3(-1.6, 0.01, 1.0), Vector3(6.2, 0.04, 2.4), Color("9e947c"))
	add_box(town_root, Vector3(2.8, 0.01, 3.4), Vector3(9.4, 0.04, 1.7), Color("a7926a"))
	add_box(town_root, Vector3(2.0, -0.04, 5.2), Vector3(16.0, 0.08, 1.6), Color("2b6384"))
	add_box(town_root, Vector3(6.7, 0.03, 5.2), Vector3(1.8, 0.08, 2.0), Color("805e42"))

	# Shop building + glowing doorway (east of town:1,0)
	add_box(town_root, Vector3(2.2, 1.05, -0.9), Vector3(3.4, 2.1, 2.4), Color("6e7b88"))
	add_box(town_root, Vector3(2.2, 2.25, -0.9), Vector3(3.8, 0.35, 2.8), Color("2f4358"))
	# Warm glowing amber doorway facing the town square
	doorway_mesh = add_box(town_root, Vector3(1.55, 0.65, 0.34), Vector3(0.85, 1.3, 0.14), Color("ffc857"), true)
	add_box(town_root, Vector3(1.55, 1.34, 0.38), Vector3(1.05, 0.14, 0.22), Color("3c2f24"))

	# Lantern posts flanking town square & shop doorway
	add_lantern(town_root, Vector3(0.65, 0.0, 0.45))
	add_lantern(town_root, Vector3(-2.1, 0.0, 0.2))
	add_lantern(town_root, Vector3(2.6, 0.0, 2.45))

	# Low-poly trees framing the northern edge (zero camera occlusion)
	for tree_pos in [Vector3(-4.5, 0.0, -1.6), Vector3(-1.4, 0.0, -2.0), Vector3(5.0, 0.0, -1.3)]:
		add_box(town_root, tree_pos + Vector3(0.0, 0.45, 0.0), Vector3(0.32, 0.9, 0.32), Color("5a4030"))
		add_box(town_root, tree_pos + Vector3(0.0, 1.25, 0.0), Vector3(1.25, 1.0, 1.25), Color("2f5a44"))

	# Keeper NPC at town:1,0 + Vendor at shop:0,0 + Party leader
	keeper_sprite = add_billboard(town_root, Vector3(-0.5, 0.54, 0.05), make_character_texture(Color("5ee8dc"), Color("e8fff8")))
	add_shadow_disc(town_root, Vector3(-0.5, 0.03, 0.05))
	vendor_sprite = add_billboard(town_root, Vector3(2.55, 0.54, -0.35), make_character_texture(Color("f5b95b"), Color("fff2cc")))
	add_shadow_disc(town_root, Vector3(2.55, 0.03, -0.35))

	party_leader = add_billboard(town_root, Vector3(-3.0, 0.54, 1.0), make_character_texture(Color("fff5dc"), Color("d96b43")))
	party_leader_shadow = add_shadow_disc(town_root, Vector3(-3.0, 0.03, 1.0))


func build_battle_scene() -> void:
	battle_root = Node3D.new()
	battle_root.visible = false
	add_child(battle_root)

	# Battle arena floor & backdrop pillars
	add_box(battle_root, Vector3(0.0, -0.18, 0.0), Vector3(12.0, 0.36, 8.0), Color("4f6653"))
	add_box(battle_root, Vector3(0.0, 0.01, 0.0), Vector3(8.5, 0.04, 4.6), Color("8e8368"))
	add_box(battle_root, Vector3(-3.8, 1.0, -2.5), Vector3(1.2, 2.0, 1.2), Color("53606e"))
	add_box(battle_root, Vector3(3.8, 1.0, -2.5), Vector3(1.2, 2.0, 1.2), Color("53606e"))
	add_lantern(battle_root, Vector3(0.0, 0.0, -2.3))

	# Enemy target (left) with high-contrast target ring
	battle_enemy_sprite = add_billboard(battle_root, Vector3(-2.1, 0.78, 0.0), make_enemy_texture(1), 0.13)
	add_shadow_disc(battle_root, Vector3(-2.1, 0.03, 0.0), 0.52)
	battle_target_ring = add_box(battle_root, Vector3(-2.1, 0.04, 0.0), Vector3(1.35, 0.05, 1.35), Color("ff6c85"), true)

	# 4 party members (right) with distinct class palettes + active turn marker
	var palettes := [
		[Color("fff5dc"), Color("d96b43")],  # Ira (warden)
		[Color("80d4ff"), Color("fff088")],  # Neri (spark)
		[Color("92e082"), Color("4a6f44")],  # Toma (ranger)
		[Color("f5d7ff"), Color("ffffff")],  # Vale (medic)
	]
	for idx in range(4):
		var pos := Vector3(1.45 + idx * 0.60, 0.54, -1.85 + idx * 1.20)
		var sp := add_billboard(battle_root, pos, make_character_texture(palettes[idx][0], palettes[idx][1]))
		add_shadow_disc(battle_root, Vector3(pos.x, 0.03, pos.z))
		battle_party_sprites.append(sp)
	battle_active_marker = add_box(battle_root, Vector3(1.45, 0.05, -1.85), Vector3(1.0, 0.06, 1.0), Color("ffd859"), true)


func build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)

	hud_panel = ColorRect.new()
	hud_panel.position = Vector2(20, 20)
	hud_panel.size = Vector2(560, 120)
	hud_panel.color = Color(0.08, 0.15, 0.23, 0.90)
	hud_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(hud_panel)

	hud_title = Label.new()
	hud_title.position = Vector2(14, 8)
	hud_title.add_theme_color_override("font_color", Color("fff6df"))
	hud_panel.add_child(hud_title)

	hud_body = Label.new()
	hud_body.position = Vector2(14, 34)
	hud_body.add_theme_color_override("font_color", Color("cce6ff"))
	hud_panel.add_child(hud_body)

	hud_controls = Label.new()
	hud_controls.position = Vector2(14, 84)
	hud_controls.add_theme_color_override("font_color", Color("ffd580"))
	hud_panel.add_child(hud_controls)

	battle_banner = ColorRect.new()
	battle_banner.position = Vector2(20, 154)
	battle_banner.size = Vector2(560, 44)
	battle_banner.color = Color(0.28, 0.09, 0.15, 0.92)
	battle_banner.visible = false
	layer.add_child(battle_banner)

	battle_banner_label = Label.new()
	battle_banner_label.position = Vector2(14, 8)
	battle_banner_label.add_theme_color_override("font_color", Color("ffe8ee"))
	battle_banner.add_child(battle_banner_label)

	apply_text_scale()
