# A02-S03 · Play one battle action at a time. Presentation only: it holds no bridge and
# sends no command. contact and finished report picture timing, never a result.
extends Node3D

signal contact(clip: String)
signal finished(clip: String)

# Ordered core events that move a hero. An empty clip is a caption or enemy cue.
const CUES := {
	"hit": "attack", "miss": "attack", "spell_hit": "cast", "item_used": "cast",
	"hurt": "hurt", "down": "fallen", "victory": "victory",
	"encounter": "", "fled": "", "retargeted": "", "coins_awarded": ""}
var data: Dictionary
var sprite := Sprite3D.new()
var clip := "ready"
var column := 0
var elapsed := 0.0
var reduced := false
var touched := true
var over := true
var home := Vector3.ZERO
var ahead := Vector3.ZERO


# Callers must refuse an unmapped event instead of guessing a pose.
static func known(kind: String) -> bool:
	return CUES.has(kind)


func setup(cast: Dictionary, key: String, forward: Vector3) -> void:
	data = cast
	name = key.replace(".", "_")
	ahead = forward
	var side := int(data.cell)
	var size := Vector2i(side * int(data.columns), side * data.clips.size())
	var raw := Marshalls.base64_to_raw(data.sheets[key].rgba).decompress(size.x * size.y * 4, FileAccess.COMPRESSION_DEFLATE)
	sprite.texture = ImageTexture.create_from_image(Image.create_from_data(size.x, size.y, false, Image.FORMAT_RGBA8, raw))
	sprite.hframes = int(data.columns)
	sprite.vframes = data.clips.size()
	sprite.offset = Vector2(0, side / 2.0)
	sprite.pixel_size = 1.0 / 32
	sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	sprite.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	add_child(sprite)
	show_frame()


func length(which: String) -> float:
	var total := 0.0
	for ms: float in data.clips[which].ms: total += ms / 1000
	return total


func play(which: String) -> bool:
	if not data.clips.has(which):
		push_error("unmapped battle action " + which)
		return false
	clip = which
	column = 0
	elapsed = 0
	touched = data.clips[which].contact == null
	over = bool(data.clips[which].loop)
	advance(0)
	return true


# Jump to the end of an action. The cues still arrive once and in order.
func skip() -> void:
	if not over: advance(length(clip))


func advance(delta: float) -> void:
	elapsed += delta
	var info: Dictionary = data.clips[clip]
	var ms: Array = info.ms
	var total := length(clip)
	var at := fmod(elapsed, total) if info.loop else minf(elapsed, total - 0.0001)
	column = 0
	while column < ms.size() - 1 and at >= float(ms[column]) / 1000:
		at -= float(ms[column]) / 1000
		column += 1
	var reached := info.contact != null and column >= int(info.contact)
	# Reduced motion holds the one pose that explains the action. No loop, step or shake.
	if reduced: column = 0 if info.contact == null else int(info.contact)
	show_frame()
	if reached and not touched:
		touched = true
		contact.emit(clip)
	if not over and elapsed >= total:
		over = true
		var done := clip
		if done != "fallen": play("ready")
		finished.emit(done)


func show_frame() -> void:
	sprite.frame = data.clips.keys().find(clip) * int(data.columns) + column
	var step := 0.0
	if not reduced and clip == "attack":
		step = clampf(elapsed / 0.24, 0, 1) * clampf((length("attack") - elapsed) / 0.2, 0, 1)
	position = home + ahead * step * 0.7
