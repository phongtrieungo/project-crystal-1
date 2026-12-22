# GW-07 isolated keyboard probe. No Chapter commerce or player saves.
extends "res://field.gd"

var opener := Button.new()
var shop := PanelContainer.new()
var buy := Button.new()
var back := Button.new()
var price := Label.new()
var intents: Array[String] = []
var faults: Array[String] = []
var broken := OS.get_cmdline_user_args().has("--broken")
var balance := 10


func _ready() -> void:
	super._ready()
	panel.hide()
	get_window().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	opener.text = "Outfitter"
	opener.position = Vector2(16, 16)
	add_child(opener)
	opener.pressed.connect(open_shop)
	var center := CenterContainer.new()
	add_child(center)
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.add_child(shop)
	var style := StyleBoxFlat.new()
	style.bg_color = Color("102635")
	style.set_content_margin_all(20)
	shop.add_theme_stylebox_override("panel", style)
	var stack := VBoxContainer.new()
	stack.add_theme_constant_override("separation", 12)
	shop.add_child(stack)
	price.text = "Reed blade    •    Price 6 coins    •    Purse 10 coins"
	price.add_theme_font_size_override("font_size", 20)
	price.add_theme_color_override("font_color", Color("fff1ce"))
	price.clip_text = broken
	price.custom_minimum_size.x = 240 if broken else 0
	stack.add_child(price)
	buy.text = "Buy reed blade"
	back.text = "Cancel (Esc)"
	for button: Button in [buy, back]:
		stack.add_child(button)
		button.focus_mode = Control.FOCUS_ALL
		button.focus_entered.connect(mark.bind(button))
	for button: Button in [buy, back]:
		var path := button.get_path_to(back if button == buy else buy)
		button.focus_neighbor_top = path
		button.focus_neighbor_bottom = path
		button.focus_next = path
		button.focus_previous = path
	buy.pressed.connect(close_shop.bind(true))
	back.pressed.connect(close_shop.bind(false))
	shop.hide()
	run_probe.call_deferred()


func mark(button: Button) -> void:
	buy.text = ("> " if button == buy else "") + "Buy reed blade"
	back.text = ("> " if button == back else "") + "Cancel (Esc)"


func open_shop() -> void:
	held = -1
	opener.focus_mode = Control.FOCUS_NONE
	shop.show()
	back.grab_focus()


func close_shop(confirm: bool) -> void:
	if confirm:
		intents.append("reed_blade")
		if broken:
			balance -= 6
	shop.hide()
	opener.focus_mode = Control.FOCUS_ALL
	opener.grab_focus()


func _input(event: InputEvent) -> void:
	if not shop.visible or not event is InputEventKey:
		return
	if event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close_shop(false)
	elif broken and event.keycode == KEY_UP:
		super._unhandled_key_input(event)


func _unhandled_key_input(event: InputEvent) -> void:
	if shop.visible:
		get_viewport().set_input_as_handled()
	else:
		super._unhandled_key_input(event)


func tap(code: Key) -> void:
	for down in [true, false]:
		var key := InputEventKey.new()
		key.keycode = code
		key.pressed = down
		get_viewport().push_input(key)


func check_focus(button: Button) -> void:
	if not button.has_focus() or (button != opener and not button.text.begins_with("> ")):
		faults.append("focus " + button.text)


func run_probe() -> void:
	await get_tree().process_frame
	for profile in [1, 2]:
		last_state = dispatch("start %d" % profile)
		sync_field(true)
		var before: String = last_state.bytes
		balance = 10
		opener.grab_focus()
		tap(KEY_ENTER)
		check_focus(back)
		tap(KEY_UP)
		check_focus(buy)
		tap(KEY_TAB)
		check_focus(back)
		tap(KEY_DOWN)
		check_focus(buy)
		tap(KEY_W)
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var font := price.get_theme_font("font")
		var needed := font.get_string_size(price.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 20)
		if price.size.x < needed.x or price.size.y < needed.y or not get_viewport().get_visible_rect().encloses(shop.get_global_rect()):
			faults.append("clipped price")
		if last_state.bytes != before:
			faults.append("field moved")
		if profile == 1:
			get_viewport().get_texture().get_image().save_png(OS.get_cmdline_user_args()[0])
		tap(KEY_ESCAPE)
		check_focus(opener)
		if shop.visible or not intents.is_empty():
			faults.append("cancel")
		tap(KEY_ENTER)
		tap(KEY_UP)
		tap(KEY_ENTER)
		check_focus(opener)
		if shop.visible or intents != ["reed_blade"]:
			faults.append("intent")
		if balance != 10:
			faults.append("local deduction")
		if last_state.bytes != before:
			faults.append("field changed")
		print("GW-07 ", get_viewport().get_visible_rect().size, " profile ", profile, " intents ", JSON.stringify(intents))
		intents.clear()
		tap(KEY_UP)
		if not broken and (last_state.tick != 1 or last_event != 1):
			faults.append("field did not resume")
	print("GW-07 faults ", JSON.stringify(faults))
	get_tree().quit(0 if faults.is_empty() else 1)
