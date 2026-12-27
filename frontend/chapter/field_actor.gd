extends Node3D

const CAST = preload("res://field_cast.gd").DATA
const ROW := [2, 3, 0, 1] # Native NESW to A02 SWNE.
const STEP := 0.2 # Match the held-key repeat. Four exposures cover one tile.
const COLS: int = CAST.columns
const QUARTER := 0.12

var sprite := Sprite3D.new()
var origin: Vector3
var target: Vector3
var facing := 0
var previous := 0
var walking := false
var left := false # Alternate feet so one full stride spans two tiles.
var elapsed := 0.0
var turn_time := 0.0
var priority: int


func _init(key: String, order: int) -> void:
	name = key.replace(".", "_")
	priority = order
	var bytes := Marshalls.base64_to_raw(CAST.sheets[key].rgba)
	var w := int(CAST.cell[0]) * COLS
	var h := int(CAST.cell[1]) * 4
	var pixels := bytes.decompress(w * h * 4, FileAccess.COMPRESSION_DEFLATE)
	var image := Image.create_from_data(w, h, false, Image.FORMAT_RGBA8, pixels)
	sprite.texture = ImageTexture.create_from_image(image)
	sprite.hframes = COLS
	sprite.vframes = 4
	sprite.offset = Vector2(0, CAST.cell[1] / 2.0)
	sprite.pixel_size = 1.0 / 32
	sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	add_child(sprite)


func aim(point: Vector3, direction: int, snap: bool, reduced: bool) -> void:
	if not snap and point == target and direction == facing:
		return
	origin = position
	walking = point != target and not snap
	left = false if snap else left != walking
	target = point
	previous = direction if snap else facing
	facing = direction
	turn_time = 0.0 if walking or facing == previous else QUARTER
	if turn_time > 0 and abs(facing - previous) == 2:
		turn_time *= 2
	elapsed = 0.0
	advance(0, reduced)


func advance(delta: float, reduced: bool) -> void:
	elapsed += delta
	if reduced:
		walking = false
		turn_time = 0
		elapsed = 0
	var direction := facing
	var col := 0
	if walking and elapsed < STEP:
		var progress := elapsed / STEP
		position = origin.lerp(target, progress)
		col = (2 if left else 6) + int(progress * 4)
	else:
		position = target
		if elapsed < turn_time:
			var midway := (previous + 1) % 4
			var old := previous if elapsed < QUARTER else midway
			var next := midway if turn_time > QUARTER and elapsed < QUARTER else facing
			var lead := fmod(elapsed, QUARTER) < QUARTER / 2
			direction = old if lead else next
			col = 10 if lead else 11
		elif not reduced and fmod(elapsed + (4 - priority) * 0.23, 1.56) >= 1.44:
			# Stagger blinks so the entire party does not blink in unison.
			col = 1
	sprite.frame = ROW[direction] * COLS + col
