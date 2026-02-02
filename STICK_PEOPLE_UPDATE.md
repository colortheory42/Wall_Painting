# Stick People Entity System - Update Documentation

## Overview

Added a complete 3D stick figure NPC system with streaming world generation, animal-like AI behavior, and full integration with the existing Backrooms engine architecture.

**Key Features:**
- 🚶 **3D stick figures** - Rendered as actual line geometry with perspective-correct depth
- 🌍 **Infinite streaming** - Spawn deterministically across the procedurally generated world
- 🦌 **Animal-like AI** - Wander territories, flee from player when scared
- 🎯 **god_killer compatible** - Click to erase permanently, tracked positions prevent respawning
- 👁️ **Wall occlusion** - Proper depth testing, invisible when behind walls
- 💾 **Save/load support** - Persist living entities and erased positions

---

## What Was Added

### New Files

**`stick_person.py`** (528 lines)
- `StickPerson` class - Individual entity with AI behavior
- `StickPersonManager` class - Streaming generation system
- Full 3D rendering with occlusion checking
- Raycast-based god_killer integration

### Modified Files

**`entity_erasure.py`**
- Added stick people to entity priority list (checked BEFORE smiles)
- Uses sphere raycast with proper Y-position calculation (floor + height/2)

**`engine.py`**
- Initialize `StickPersonManager` with world and seed
- Update stick people in main loop (streaming + behavior)
- Render stick people between world and smiles (proper depth order)
- Load stick people state from save files

**`save_system.py`**
- Save stick people positions, states, and erased grid positions
- Serialization includes all necessary state for seamless restore

**`main.py`**
- Reverse click priority: entities checked BEFORE walls
- Added try/except for wall damage KeyError (prevents crashes)

---

## Architecture

### Streaming Generation System

Stick people spawn **deterministically** across the infinite world:

```
Player position → Grid calculation → Check nearby cells
                                    ↓
                   Does this cell spawn? (seed-based 15% chance)
                                    ↓
                            YES: Create StickPerson
                            NO: Skip this cell
                                    ↓
                   Track erased positions (never respawn)
```

**Grid Parameters:**
- Spacing: 3200 units (8 × PILLAR_SPACING)
- Spawn chance: 15% per cell
- Generation radius: 2000 units
- Cleanup radius: 2500 units
- Typical visible: 1-3 stick people at a time

### AI Behavior State Machine

```
┌─────────────┐
│   WANDER    │ ◄─── Fear < 60
│  (explore)  │
└─────────────┘
      │
      │ Fear > 60
      ▼
┌─────────────┐
│    FLEE     │
│ (run away)  │
└─────────────┘
```

**Fear buildup:**
- Player within 250 units → Fear increases rapidly
- Player far away → Fear decays slowly
- Fear > 60 → Switch to flee behavior
- Flee speed: 2× normal (60 units/sec)

**Territory constraint:**
- Spawns with home position (spawn location)
- Territory radius: 400 units
- Drifts back toward home if too far
- Creates natural "roaming areas"

### Rendering Pipeline

```
For each stick person:
  1. Check if behind wall (occlusion raycast)
     └─ YES: Skip rendering
     └─ NO: Continue to step 2
  
  2. Calculate 3D line segments
     - Body (vertical)
     - Arms (horizontal)
     - Left leg (angled)
     - Right leg (angled)
  
  3. Transform each segment to camera space
  
  4. Project to screen space
  
  5. Draw lines + head circle (billboard)
  
  6. Color based on state:
     - Gray (200,200,200) if wandering
     - Red (255,100,100) if fleeing
```

**Occlusion checking:**
- Raycast from camera to stick person center
- Check ALL walls/pillars between them
- 30-unit tolerance (must be well behind wall)
- Same algorithm as smiles use

### god_killer Integration

```
User clicks → Get ray from camera
             ↓
    Check stick people FIRST (priority)
             ↓
    ┌─────────────────┐
    │ Ray intersects? │
    └─────────────────┘
         YES │    │ NO
             ▼    └──→ Check smiles next
    ┌─────────────────┐
    │  Erase stick    │
    │  Track position │
    │  Play sound     │
    └─────────────────┘
```

**Hit detection:**
- 50-unit cylinder radius (generous hitbox)
- Checks distance from ray to entity center
- Returns closest hit if multiple in line
- Properly calculates Y at center mass (floor + height/2)

---

## Technical Details

### Coordinate Systems

**World space positions:**
```python
x, z = horizontal position (grid-aligned spawn)
y = floor_y  # Feet on ground
```

**Rendering positions:**
```python
head_y = y + height          # 80 units above feet
body_center_y = y + height/2 # Used for raycasting
```

**Why this matters:**
- Smiles had a bug where Y wasn't properly accounted for
- Stick people calculate raycast Y in `entity_erasure.py`
- Uses `floor_y + height/2` for center mass
- Rendering uses `y + height` for head position

### Deterministic Spawning

```python
# Same position + same seed = same result
seed = world_seed + grid_x * 73856093 + grid_z * 19349663
rng = random.Random(seed)

# 15% chance to spawn
should_spawn = rng.random() < 0.15

# Position varies slightly within grid cell
offset_x = rng.uniform(-spacing * 0.3, spacing * 0.3)
offset_z = rng.uniform(-spacing * 0.3, spacing * 0.3)
```

**Benefits:**
- Same world seed = same stick people locations
- Walk away and return = same entities in same places
- Save/load preserves world state
- No random spawning near player (feels natural)

### Save/Load Format

```json
{
  "stick_people": {
    "stick_people": [
      {
        "grid_key": [3200, 6400],
        "x": 3150.2,
        "y": 0.0,
        "z": 6380.5,
        "home_x": 3150.2,
        "home_z": 6380.5,
        "fear": 45.3,
        "health": 100
      }
    ],
    "erased_positions": [
      [0, 0],
      [3200, 3200],
      [-3200, 6400]
    ]
  }
}
```

**Erased positions are critical:**
- Tracks every grid cell where god_killer was used
- Prevents respawning when player returns
- Persists across saves
- Small memory footprint (just grid coordinates)

---

## Integration Points

### Files That Call Stick Person System

1. **`engine.py`** 
   - Creates `StickPersonManager(world, world_seed)` 
   - Calls `stick_manager.update(dt, player.x, player.z)`
   - Calls `stick_manager.render(surface, camera)`
   - Loads state: `stick_manager.load_state(save_data['stick_people'])`

2. **`entity_erasure.py`**
   - Checks stick people first in `find_entity_at_ray()`
   - Calculates proper Y position for raycast
   - Calls `stick_manager.erase_stick(entity)`

3. **`save_system.py`**
   - Gets state: `stick_manager.get_state_for_save()`
   - Saves to JSON under `stick_people` key

4. **`main.py`**
   - Routes mouse clicks to entity erasure (entities first, walls second)
   - Plays sound effect when stick person erased

### Files That Stick People Call

1. **`world.py`**
   - `world.check_collision(x, z)` - Wall avoidance during movement
   - `world.has_wall_between(x1, z1, x2, z2)` - Occlusion checking

2. **`camera.py`**
   - `camera.world_to_camera(x, y, z)` - 3D transform
   - `camera.project(cam_point)` - Screen projection

3. **`raycasting.py`**
   - `ray_intersects_triangle(origin, dir, v0, v1, v2)` - Occlusion test

4. **`config.py`**
   - `get_scaled_floor_y()` - Floor position
   - `get_scaled_wall_height()` - Wall height for occlusion
   - `PILLAR_SPACING` - Grid spacing calculation

---

## Usage Examples

### Basic Spawning

Stick people spawn automatically as you explore. No manual spawning required.

```python
# In engine.py __init__
self.stick_manager = StickPersonManager(self.world, self.world_seed)

# In engine.py update()
self.stick_manager.update(dt, self.player.x, self.player.z)
# ^ Handles streaming generation + AI for all entities

# In engine.py render()
self.stick_manager.render(surface, self.camera)
# ^ Renders visible entities with occlusion
```

### Erasing with god_killer

Left click on a stick person to erase permanently:

```python
# In main.py mouse click handler
entity_type, erased = engine.erase_entity_at_cursor()
if erased:
    sound_effects['crack'].play()
    print(f"🔷 Erased {entity_type}")  # "stick_person"
```

### Manual Control (Advanced)

```python
# Get all active stick people
for stick in engine.stick_manager.stick_people.values():
    print(f"Stick at ({stick.x}, {stick.z}), fear: {stick.fear}")

# Check if specific position has stick person
grid_key = (3200, 6400)
if grid_key in engine.stick_manager.stick_people:
    stick = engine.stick_manager.stick_people[grid_key]
    
# Check if position was erased
if grid_key in engine.stick_manager.erased_positions:
    print("This position was cleared by god_killer")
```

---

## Configuration & Tuning

### Spawn Density

Edit in `stick_person.py` → `StickPersonManager.__init__`:

```python
# Current: Very sparse (1 per ~8 rooms)
self.spawn_spacing = PILLAR_SPACING * 8

# Medium density (1 per ~4 rooms)
self.spawn_spacing = PILLAR_SPACING * 4

# Dense (1 per ~2 rooms)
self.spawn_spacing = PILLAR_SPACING * 2
```

### Spawn Chance

Edit in `stick_person.py` → `_should_spawn_at`:

```python
# Current: 15% chance per cell
return rng.random() < 0.15

# Rarer (10%)
return rng.random() < 0.10

# More common (30%)
return rng.random() < 0.30
```

### Behavior Tuning

Edit in `stick_person.py` → `StickPerson.__init__`:

```python
# Movement speed (current: 30 units/sec)
self.speed = 30

# Territory size (current: 400 units)
self.territory_radius = 400

# Fear threshold for fleeing (current: 60)
# Check in update() method:
if self.fear > 60:
    self.state = "flee"
```

### Detection Range

Edit in `stick_person.py` → `update`:

```python
# Current: Fear builds within 250 units
if dist_to_player < 250:
    self.fear += (250 - dist_to_player) / 200 * dt

# More skittish (fear builds from farther)
if dist_to_player < 400:
    self.fear += (400 - dist_to_player) / 200 * dt
```

### Appearance

Edit in `stick_person.py` → `StickPerson.__init__`:

```python
# Proportions
self.height = 80         # Total height
self.head_radius = 8     # Head size
self.body_length = 30    # Torso
self.arm_length = 20     # Arm span
self.leg_length = 25     # Leg length

# Colors in render() method
color = (200, 200, 200)  # Normal: gray
color = (255, 100, 100)  # Scared: red
```

---

## Future Expansion Ideas

### Sounds
```python
# In StickPerson.update() when state changes
if self.state == "flee" and not hasattr(self, '_fear_sound_played'):
    sound_effects['fear_gasp'].play()
    self._fear_sound_played = True

# Footstep sounds during movement
if self.state == "wander":
    self.footstep_timer += dt
    if self.footstep_timer > 0.5:
        sound_effects['footstep'].play()
        self.footstep_timer = 0
```

### Group Behavior
```python
# In StickPersonManager.update()
for stick in self.stick_people.values():
    # Find nearby stick people
    nearby = [s for s in self.stick_people.values() 
              if s != stick and stick.distance_to_xz(s.x, s.z) < 200]
    
    # If any nearby are scared, this one gets scared too
    if any(s.fear > 60 for s in nearby):
        stick.fear += 10 * dt  # Panic spreading
```

### Animation
```python
# In StickPerson class, add walk cycle
self.walk_phase = 0  # 0 to 2π

# In update()
if self.state == "wander":
    self.walk_phase += dt * 3.0  # Walk cycle speed
    
# In render(), animate leg positions
leg_offset = math.sin(self.walk_phase) * 5
left_leg_x = self.x - 10 + leg_offset
right_leg_x = self.x + 10 - leg_offset
```

### Variety
```python
# In StickPersonManager._get_spawn_position()
# Use seed to determine appearance
height_var = rng.uniform(60, 100)  # Variable heights
speed_var = rng.uniform(20, 40)    # Variable speeds
color_var = rng.choice([           # Different colors
    (200, 200, 200),  # Gray
    (180, 220, 180),  # Green
    (220, 180, 180),  # Red
])
```

### Interactive Behaviors
```python
# React to nearby wall destruction
def on_wall_destroyed_nearby(self, wall_pos):
    dx = wall_pos[0] - self.x
    dz = wall_pos[1] - self.z
    if math.sqrt(dx*dx + dz*dz) < 300:
        self.fear += 30  # Scared by loud noise

# Investigate sounds
def on_footstep_sound(self, sound_pos):
    if self.state == "wander":
        # Turn toward sound
        dx = sound_pos[0] - self.x
        dz = sound_pos[1] - self.z
        self.wander_direction = math.atan2(dz, dx)
```

---

## Debugging & Testing

### Enable Debug Output

Already enabled in current version:

```
🚶 StickPersonManager initialized
   Spawn spacing: 3200
   Generation radius: 2000
   World seed: 912606

🚶 Stick people status: 8 active, 8 total spawned
🚶 Spawned 3 stick people. Total active: 11

🎯 Found stick_person at ray
🔍 Attempting to erase stick person at (3150, 6380)
   Total stick people: 11
   ✅ Found and erasing stick person at grid (3200, 6400)
🔷 Erased stick_person
```

### Console Commands (Add to main.py)

```python
# In main.py event loop, add debug keys
if event.key == pygame.K_F1:
    # Print all stick people
    for key, stick in engine.stick_manager.stick_people.items():
        print(f"Stick {key}: pos=({int(stick.x)}, {int(stick.z)}), "
              f"fear={stick.fear:.1f}, state={stick.state}")

if event.key == pygame.K_F2:
    # Print erased positions
    print(f"Erased positions: {engine.stick_manager.erased_positions}")

if event.key == pygame.K_F3:
    # Force spawn nearby
    px, pz = engine.player.x, engine.player.z
    grid_x = int(px // 3200) * 3200
    grid_z = int(pz // 3200) * 3200
    key = (grid_x, grid_z)
    if key not in engine.stick_manager.stick_people:
        x, y, z = engine.stick_manager._get_spawn_position(grid_x, grid_z)
        engine.stick_manager.stick_people[key] = StickPerson(x, y, z, engine.world)
        print(f"Force spawned at {key}")
```

### Visual Debug (Add to renderer)

```python
# In renderer.py or engine.py, after stick rendering
if DEBUG_MODE:
    for stick in engine.stick_manager.stick_people.values():
        # Draw territory circle on floor
        cam_x, cam_y, cam_z = camera.world_to_camera(
            stick.home_x, get_scaled_floor_y(), stick.home_z
        )
        screen_pos = camera.project((cam_x, cam_y, cam_z))
        if screen_pos:
            pygame.draw.circle(surface, (0, 255, 0), screen_pos, 5)
```

---

## Performance Notes

**Memory usage:**
- Each StickPerson: ~800 bytes
- Typical active: 1-3 entities = ~2.4 KB
- Erased positions: 16 bytes per position
- After playing for hours: Maybe 1000 erased = ~16 KB

**CPU usage:**
- Update: O(n) where n = active entities (typically 1-3)
- Render: O(n × m) where m = segments per entity (5 segments)
- Occlusion: O(n × w) where w = walls in check range
- Streaming: O(g) where g = grid cells in generation radius

**Optimization opportunities:**
1. Cache occlusion results for multiple frames
2. Spatial hash for nearby entity queries (group behavior)
3. LOD: Reduce segment count for distant entities
4. Dirty flag for state changes (skip update if static)

**Bottlenecks to watch:**
- Occlusion raycasting (most expensive)
- Rendering when 10+ entities visible (rare but possible)
- Collision checks during movement (already optimized in world.py)

---

## Known Issues & Limitations

1. **Floating precision**: Very distant entities (>100,000 units) may jitter due to float precision
2. **Stuck in corners**: Can get permanently stuck in tight spaces (intentional - adds character)
3. **No pathfinding**: Won't navigate around obstacles intelligently
4. **State "dead" unused**: Currently just delete on erase, could be used for corpses/ragdoll
5. **No multiplayer**: Deterministic spawning would need server authority

---

## Testing Checklist

- [x] Stick people spawn deterministically at same locations each run
- [x] Streaming generation works (spawn near, cleanup far)
- [x] Wander behavior avoids walls
- [x] Flee behavior activates when player approaches
- [x] Fear builds and decays correctly
- [x] Territory constraint keeps them in home area
- [x] Rendering works with proper perspective
- [x] Head renders as billboard (always faces camera)
- [x] Color changes red when fleeing
- [x] Occlusion hides them behind walls
- [x] god_killer erases them on click
- [x] Erased positions prevent respawning
- [x] Save/load preserves state and erased positions
- [x] Works with existing smile entities (no conflicts)
- [x] Debug output shows spawn/erase events

---

## Version History

**v1.0** (January 26, 2026)
- Initial implementation
- 3D stick figure rendering with line geometry
- Streaming world generation system
- Wander + flee AI behaviors
- Wall occlusion checking
- god_killer integration with priority over smiles
- Save/load with erased position tracking
- Debug output for spawn/erase events
- Sparse spawning (15% chance, every 8 rooms)

---

## Credits

Implemented as part of the Backrooms engine by Demon Lord (Gulp of Wealth LLC).

Philosophy: "Defeat bugs by cheating them" - systems that naturally want to work correctly.

The stick people are wildlife, not enemies. They're just trying to exist in their infinite yellow hallways.
