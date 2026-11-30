# HD-2D rendering specification

### 6.1. Art direction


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

The project should not depend on AI-generated backgrounds alone. A coherent asset pipeline and art-direction guide are more important than generating hundreds of individually attractive images.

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
