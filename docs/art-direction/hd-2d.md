# HD-2D rendering specification

### 6.1. Art direction


Use [Lantern Ford at dusk](../../specs/chapter-01/design-decisions.md#dd-01--lantern-ford-at-dusk) as the first composition brief. Layer original pixel characters, textured buildings and raised terrain within the approved camera and scale. Check silhouettes, entrances and paths with reduced lighting.

The graphical direction consists of:

| Element | Implementation |
|--------|--------|
| Characters | Pixel-art sprites rendered on 3D billboards |
| Buildings | Low-poly meshes with pixel-art textures |
| Ground | Modular tiles and procedural meshes |
| Trees | Low-poly or layered billboard vegetation |
| Water | Animated shader with configurable reflections |
| Lighting | Baked lighting with limited dynamic lights |
| Shadows | Low-resolution shadows and contact shadows |
| Camera | Orthographic or low-FOV perspective |
| Atmosphere | Fog, particles, subtle bloom |
| Depth of field | Optional, desktop quality profile |
| Battle effects | Sprite animation, particles and camera motion |

The project should not depend on AI-generated backgrounds alone. Generated characters follow the [generated art rule](../../specs/assets/generated-art.md). A coherent asset pipeline and art-direction guide are more important than generating hundreds of individually attractive images.

### 6.2. Map generation architecture

Conceptual illustration of semantic tile conversion into a 3D environment.

The pipeline:

```text
ROM map data
    ↓
Decoded tile grid
    ↓
Semantic tile classification
    ↓
Terrain and object definitions
    ↓
Procedural 3D scene generation
    ↓
Optional artist-authored overrides
    ↓
Godot scene
```

Example mapping configuration:

```json
{
  "schemaVersion": 1,
  "tiles": {
    "terrain.grass": {
      "mesh": "grass_tile",
      "material": "grass",
      "height": 0,
      "walkable": true
    },
    "terrain.wall": {
      "mesh": "stone_wall",
      "height": 2,
      "walkable": false
    },
    "terrain.water": {
      "mesh": "water_plane",
      "material": "animated_water",
      "walkable": false
    }
  }
}
```

This uses illustrative semantic IDs, not actual ROM tile indices.

The renderer can create visually complex scenes while the core retains the authoritative, relatively simple tile-based world.

Start the camera trial at 45° rotation and 35–45° elevation, using orthographic projection. Compare the same doorway, NPC and battle target in daylight and at night. Check occlusion, nearest-neighbor sprite sampling, sprite feet on the collision grid and readability with reduced effects enabled. Use original placeholder assets for the trial.

## Original art guide · A01-S02

The maintainer approved these dimensions, palette roles and orthographic camera on 2026-12-20 for [#135](https://github.com/phongtrieungo/project-crystal-1/issues/135). Use them as the starting point for original sources. The test courier remains a placeholder. See the [rendered trial and source inventory](../knowledge/asset-scale.md).

### Authoring grid

Coordinates measure from the top left to pixel boundaries. Keep the full transparent frame and the same pivot in every facing and pose. Work at 1×, then check nearest-neighbor 2× output.

| Element | Source | 2× | Anchor and use |
|---|---|---|---|
| Ground | 32×32 | 64×64 | Center (16,16) on a one-unit square. Projection foreshortens the square. |
| Field actor | 40×60 | 80×120 | Soles at bottom center (20,60). Chapter 01 uses this size since the [2026-12-27 hero decision](../knowledge/hero-designs.md). |
| Earlier field actor | 32×48 | 64×96 | Soles at bottom center (16,48). A02-S01 roles and prototype trials keep this size. |
| Battle actor | 64×64 | 128×128 | Soles at (32,64). Leave room on both sides for equipment and attack poses. |
| Opponents | 48×48, 64×64 or 128×128 | 2× of each | Bottom center on the ground, also when hovering. See the [size tiers](../knowledge/foe-designs.md#size-and-anchors). |
| Target icon | 24×24 | 48×48 | Bottom center (12,24). The trial places this anchor 60 source pixels above the battle pivot. Check actual clearance for each pose. |

Use a 45° yaw and 40° elevation. At 35° the roof approaches the top of the frame and the visible strip of ground narrows. At 45° more ground separates the feet from the posts. The middle view keeps both the door and shoreline readable and matches the Chapter 01 camera. Check 35° and 45° again when dressing maps.

For pixel inspection, set orthographic height to source viewport height divided by 32. Round the projected foot to the nearest source pixel before integer scaling. Apply the correction to the billboard alone. Keep depth testing enabled. If a contact shadow clips the soles, bias the billboard toward the camera along the view ray. The trial uses 0.06 world units. Recheck occlusion near walls before using that bias in a game scene. Never move the core position, collision grid or door trigger to correct the artwork.

### Palette and lighting

| Role | Trial colors | Use |
|---|---|---|
| Ink and night rim | `#211D38` and `#FFDF95` | One source pixel of continuous dark ink along the silhouette. Add a warm outer pixel against dark terrain. Keep the soles on the pivot. |
| Cloth and direction | `#146275`, `#42B8AF`, `#B93446` | Separate coat, lit folds and scarf. A cap brim, visible face or back panel must also communicate facing. |
| Interaction | `#FFB747` and `#FFF9C8` | Reserve the brightest accents for lanterns and target cues. Pair a target color with a distinct shape. |
| Day ground and water | `#DCAC72` and `#26859B` | Use broad values and a continuous bank edge. Keep texture detail below actor contrast. |
| Night ground and water | `#46506B` and `#224264` | Cool the surroundings while protecting facial detail and target readability. |

Keep the reference sprites unshaded. Use zero bloom, fog and depth blur in the comparison pass. Test without contact shadows as well. Keep icon and actor edges sharp at both scales. Recheck any lighting pass that hides a contour, closes the gap below a marker or makes a doorway ambiguous. These constraints set a reference for review. Other scenes still need art and accessibility checks.
