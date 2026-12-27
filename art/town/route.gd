# A04-S03 · one input dispatch per key press. No movement or quest simulation.
extends Node3D

const Town := preload("res://town.gd")
const MOVES := {KEY_UP:1, KEY_RIGHT:2, KEY_DOWN:3, KEY_LEFT:4}
const NAMES := ["","West approach","Keeper’s square","Merchant’s house","Mill lane",
	"Lookout path","Willow bend","River bridge","Lookout","Far bank"]
var town := Town.new()
var state: Dictionary
var title := Label.new()
var guide := Label.new()
var balance := Label.new()
var notice := Label.new()
var moving := false
var elapsed := 0.0
var last_command := ""
var profile := 1


func text_line(label: Label, x: int, y: int, size: int, tint: String) -> void:
	add_child(label)
	label.position = Vector2(x,y)
	label.add_theme_font_size_override("font_size",size)
	label.add_theme_color_override("font_color",Color(tint))
	label.add_theme_constant_override("outline_size",4)


func _ready() -> void:
	add_child(town)
	town.build()
	text_line(title,22,12,23,"ffe0a0")
	text_line(balance,22,44,16,"b2e6dd")
	text_line(guide,22,648,19,"fff1c9")
	text_line(notice,22,680,16,"acdadd")
	var keys := Label.new()
	text_line(keys,720,16,15,"c5dae3")
	keys.text = "Arrows   Travel     Enter   Act\nL   Lighting      R   Restart"
	profile = 2 if "--enhanced" in OS.get_cmdline_user_args() else 1
	start()


func native(line: String) -> Dictionary:
	var raw: Variant = ClassDB.class_call_static(&"CrystalFrontendBridge",&"dispatch_line",line)
	return JSON.parse_string(str(raw))


func start() -> void:
	native("reset 7 %d" % profile)
	state = native("create_party Ira:1,Neri:2,Toma:3,Vale:4")
	town.frame_room(false)
	stride(1,town.center(Town.STOPS[1]),town.center(Town.STOPS[1]),3)
	notice.text = "Visit the merchant, then follow the road to the river."
	present()


func present() -> void:
	var p := int(state.place)
	var open := bool(state.quest.crossing_open)
	town.gate.visible = not open
	title.text = NAMES[p]
	balance.text = "%s    ·    %d coins    ·    Bridge %s" % [
		"Classic" if profile == 1 else "Enhanced",state.coins,"open" if open else "locked"]
	if state.battle.target_hp > 0:
		var enemy: String = ["","Mote","Wisp","Guardian"][int(state.battle.target)]
		guide.text = "%s   ·   %d HP      Enter   Attack with %s" % [
			enemy,state.battle.target_hp,state.party[int(state.battle.active_slot)][0]]
		return
	match p:
		1: guide.text = "→   Keeper’s square"
		2: guide.text = "→   Merchant’s house       ↓   Mill lane       Enter   Talk to keeper       ←   Town edge"
		3: guide.text = "Enter   Greet merchant       ←   Return to square"
		4: guide.text = "→   Lookout path       ↑   Keeper’s square"
		5: guide.text = "↑   Lookout       →   Willow bend       ←   Mill lane"
		6: guide.text = "→   River bridge       ←   Lookout path"
		7: guide.text = "↓   Cross the river       ←   Willow bend"
		8: guide.text = "↓   Back to the path, then go west and north to the keeper"
		9: guide.text = "Far bank reached.     R   Walk again"


func _process(delta: float) -> void:
	elapsed += delta
	town.river.set_shader_parameter("phase",int(elapsed*10)%16)


func stride(t: float, start_at: Vector3, finish: Vector3, row: int) -> void:
	town.hero.position = start_at.lerp(finish,t)+town.camera.global_basis.z*0.06
	var projected := town.camera.unproject_position(town.hero.global_position)
	var scale := 2 if town.room.visible else 1
	town.hero.offset = Vector2(0,24)+(projected.round()-projected)*Vector2(1,-1)/scale
	town.hero.frame = row*8 + (0 if t >= 1 else 2+int(t*8)%4)


func travel(a: Vector3, b: Vector3, row: int) -> void:
	stride(0,a,b,row)
	var tween := create_tween()
	tween.tween_method(stride.bind(a,b,row),0.0,1.0,a.distance_to(b)*0.115)
	await tween.finished


func walk(previous: int, place: int, direction: int) -> void:
	moving = true
	var a := town.center(Town.STOPS[previous])
	var b := town.center(Town.STOPS[place])
	if place == 3:
		await travel(a,Vector3(11.5,0,6.5),3)
		await travel(Vector3(11.5,0,6.5),Vector3(11.5,0,5.5),2)
		town.frame_room(true)
		await travel(Vector3(5.5,0,7.5),b,2)
	elif previous == 3:
		await travel(a,Vector3(5.5,0,7.5),0)
		town.frame_room(false)
		await travel(Vector3(11.5,0,5.5),Vector3(11.5,0,6.5),0)
		await travel(Vector3(11.5,0,6.5),b,1)
	else:
		await travel(a,b,(direction+1)%4)
	moving = false


func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo or moving: return
	var key: Key = event.keycode
	if key == KEY_L:
		town.lighting(not town.dark)
		return
	if key == KEY_R:
		start()
		return
	var previous := int(state.place)
	if state.battle.target_hp > 0:
		if key != KEY_ENTER: return
		last_command = "battle 1 %d %d" % [state.battle.active_slot,state.battle.target]
	elif MOVES.has(key):
		last_command = "move %d" % MOVES[key]
	elif key == KEY_ENTER and previous in [2,3]:
		last_command = "interact %d" % (2 if previous == 3 else 1)
	else:
		return
	state = native(last_command)
	notice.text = ""
	if state.status == 23:
		notice.text = "Locked. Go west twice, north to the guardian, then return to the keeper."
	elif state.status != 0:
		notice.text = "No passage that way."
	elif last_command == "interact 2":
		notice.text = "The merchant welcomes you. Trading is outside this walk."
	elif last_command == "interact 1":
		notice.text = "The river road is clear." if state.quest.crossing_open else "Defeat the guardian at the lookout."
	for effect: Array in state.events:
		if effect[0] == 13: notice.text = "Received %d coins." % effect[2]
		if effect[0] == 14: notice.text = "Guardian defeated. Return to the keeper."
	if previous != state.place:
		guide.text = "Walking to "+NAMES[int(state.place)]+"…"
		await walk(previous,int(state.place),MOVES[key])
	present()
