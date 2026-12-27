# CH01-06 original lines. Speakers use stable identities. {ira} and friends use the player's names.
extends RefCounted

const OPENING := [
	{"beacon": true, "who": "", "text": "At dusk every window in Lantern Ford keeps a lamp. The beacon gathers them all and guides the last ferry home."},
	{"beacon": false, "who": "", "text": "Tonight the beacon flickers. Then it goes dark."},
	{"beacon": false, "who": "", "text": "Out on the river, a bell. Three short rings."},
	{"beacon": false, "who": "ira", "text": "Three rings. That’s the last ferry. They can’t see the bend."},
	{"beacon": false, "who": "toma", "text": "Sen will know what happened. Keeper’s Hall, the teal roof across the square."}]

const SEN_FIRST := [
	["sen", "You heard it too. Three rings, and I have no light to answer with."],
	["neri", "I opened the clamps. Something pulled the lens right out of my hands. Listen. The pieces are still singing."],
	["sen", "Half the village says thief. I say follow the water. The millrace runs out through Reedwood."],
	["sen", "This pass opens the north gate. The outfitter and the inn are both awake, if you want to be ready."],
	["", "You received the forest pass."]]
const SEN_AGAIN := [["sen", "Up the street and through the north gate. In Reedwood, stay above the flood marks."]]
const SEN_LENS := [["sen", "I can hear it singing from here. Bring it close, {neri}."]]
const SEN_AFTER := [["sen", "Every last one of them is ashore. Go on. The east road is open."]]

const TALK := {
	"merchant": [["merchant", "Storm stock, fair prices. Have a look."]],
	"host": [["host", "Eat first, worry after. That is the rule of the house."]],
	"rested": [["host", "You look rested already, {ira}. Keep your coins and come back when you need a bed."]],
	"boatman": [["boatman", "Three short rings means trouble on the water. One long ring means everyone is home."],
		["boatman", "I have been listening for the long one all evening."]],
	"lamplighter": [["lamplighter", "One lamp can’t reach the bend. A hundred can, if something gathers them."],
		["lamplighter", "That is what the lens is for. It needs every window in the village."]]}

const LOOK := {
	"lantern": "The lens frame is empty. Every window is lit, and the beacon is still dark.",
	"ferry": "The mooring bell hangs still. A dark ferry waits just past the pier.",
	"flood_mark": "The paint shows how high the river climbed. The high path stays above it.",
	"fork": "North to Echo Cave. East to Kite Harbor. West to the old stores.",
	"reflection": "Lantern glow on wet stone. It points toward the stairs."}
const LOOK_AFTER := {
	"lantern": "A hundred small lights, gathered into one.",
	"ferry": "The ferry rests at its mooring. Its lamp is still burning."}

const HEROES := [
	{"key": "ira", "life": "Ferry hand", "role": "Warden", "line": "Steady in front. Hits hardest."},
	{"key": "neri", "life": "Keeper’s apprentice", "role": "Spark", "line": "One spell. Rest to restore it."},
	{"key": "toma", "life": "Carpenter", "role": "Ranger", "line": "Reliable bow, solid health."},
	{"key": "vale", "life": "Traveling musician", "role": "Medic", "line": "Hears what others miss."}]
const ITEMS := {
	1: {"name": "Reed guard", "price": 6, "text": "Woven armor for one hero. It will soften each hit once fights arrive in a later build."},
	2: {"name": "Tonic", "price": 3, "text": "Restores health in a fight. The whole party shares these."}}
