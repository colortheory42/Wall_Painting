"""
Stick Person Entity System
===========================
3D stick figure entities with fear/flee behavior for the Backrooms.
They wander territories, flee from threats, and can be erased by god_killer.

Streaming generation: spawn deterministically based on world position.
"""

import math
import random
import pygame
from config import CAMERA_HEIGHT, PILLAR_SPACING


class StickPerson:
    """
    A stick figure entity that exists in 3D space.
    Behaviors: wander, flee, territorial
    """
    
    def __init__(self, x, y, z, world):
        """
        Args:
            x, y, z: Initial world position
            world: Reference to World instance for collision detection
        """
        self.x = x
        self.y = y
        self.z = z
        self.world = world
        
        # Territory
        self.home_x = x
        self.home_z = z
        self.territory_radius = 400
        
        # State
        self.fear = 0
        self.hunger = 0
        self.health = 100
        self.speed = 30  # units per second
        self.state = "wander"  # wander, flee, dead
        self.last_state = "wander"  # Track state changes
        
        # Movement
        self.wander_timer = 0
        self.wander_direction = random.uniform(0, math.pi * 2)
        
        # Voice timers
        self.voice_timer = 0
        self.next_voice = random.uniform(3, 8)  # Random idle sounds
        self.state_change_sound_played = False
        
        # Rendering (stick figure proportions)
        self.height = 80
        self.head_radius = 8
        self.body_length = 30
        self.arm_length = 20
        self.leg_length = 25
        
    def distance_to_3d(self, x, y, z):
        """3D Euclidean distance."""
        return math.sqrt(
            (self.x - x)**2 + 
            (self.y - y)**2 + 
            (self.z - z)**2
        )
    
    def distance_to_xz(self, x, z):
        """2D distance (ignoring y)."""
        return math.sqrt((self.x - x)**2 + (self.z - z)**2)
    
    def update(self, dt, player_x, player_z, voice_sounds=None):
        """
        Update stick person behavior.
        
        Args:
            dt: Delta time in seconds
            player_x, player_z: Player position for fear calculation
            voice_sounds: Dict of voice sound effects (optional)
        """
        if self.health <= 0:
            self.state = "dead"
            return
        
        # Hunger increases slowly
        self.hunger += 0.02 * dt
        
        # AMBIENT HUM STRESS - The backrooms drone slowly drives them mad
        # Very slow buildup (0.5 fear per minute baseline)
        # Increases faster when they're already stressed
        hum_stress = 0.008 * dt  # Baseline: ~0.5 fear/minute
        if self.fear > 40:
            # Stressed minds are more susceptible to the drone
            hum_stress *= (1 + self.fear / 100)  # Up to 2x faster when at max fear
        self.fear += hum_stress
        
        # Fear based on player proximity (immediate danger)
        dist_to_player = self.distance_to_xz(player_x, player_z)
        if dist_to_player < 250:
            self.fear += (250 - dist_to_player) / 200 * dt
        else:
            # Fear decays VERY slowly (hum makes it hard to calm down)
            self.fear -= 0.05 * dt  # Half the original decay rate
        
        self.fear = max(0, min(100, self.fear))
        
        # Determine state
        old_state = self.state
        if self.fear > 60:
            self.state = "flee"
        else:
            self.state = "wander"
        
        # Voice on state change
        if voice_sounds and old_state != self.state:
            if self.state == "flee":
                # Sharp exhale when scared
                voice_sounds['stick_exhale'].play()
                self.state_change_sound_played = True
            elif self.state == "wander" and old_state == "flee":
                # Breath knock when calming down
                voice_sounds['stick_knock'].play()
                self.state_change_sound_played = True
        
        # Execute behavior
        if self.state == "wander":
            self.wander(dt)
            # Random stress vocalizations from the hum (when fear is building)
            if voice_sounds and self.fear > 30:
                self.voice_timer += dt
                # More frequent vocalizations when stressed
                stress_frequency = 8.0 - (self.fear / 100) * 5.0  # 8s to 3s
                if self.voice_timer > stress_frequency:
                    # Stressed wanderers make strain sounds occasionally
                    if self.fear > 50:
                        voice_sounds['stick_hum'].play()
                    else:
                        voice_sounds['stick_click'].play()
                    self.voice_timer = 0
        elif self.state == "flee":
            self.flee(player_x, player_z, dt)
            # Occasional strain hum while fleeing
            if voice_sounds and self.fear > 80:
                self.voice_timer += dt
                if self.voice_timer > 2.0:  # Every 2 seconds when very scared
                    voice_sounds['stick_hum'].play()
                    self.voice_timer = 0
        
        # Idle vocalizations (wandering only, when relatively calm)
        if voice_sounds and self.state == "wander" and self.fear < 30:
            self.voice_timer += dt
            if self.voice_timer > self.next_voice:
                # Random idle sound
                choice = random.choice(['stick_click', 'stick_knock'])
                voice_sounds[choice].play()
                self.voice_timer = 0
                self.next_voice = random.uniform(5, 12)  # Next vocalization
        
        # Stay within territory
        if self.distance_to_xz(self.home_x, self.home_z) > self.territory_radius:
            self.move_towards(self.home_x, self.home_z, dt)
    
    def wander(self, dt):
        """Random wandering with collision avoidance."""
        self.wander_timer -= dt
        
        if self.wander_timer <= 0:
            # Pick new random direction
            self.wander_direction = random.uniform(0, math.pi * 2)
            self.wander_timer = random.uniform(2, 5)
        
        # Try to move in wander direction
        move_dist = self.speed * dt
        new_x = self.x + math.cos(self.wander_direction) * move_dist
        new_z = self.z + math.sin(self.wander_direction) * move_dist
        
        # Check wall collision
        if not self.world.check_collision(new_x, new_z):
            self.x = new_x
            self.z = new_z
        else:
            # Hit wall, pick new direction
            self.wander_direction = random.uniform(0, math.pi * 2)
    
    def flee(self, target_x, target_z, dt):
        """Flee away from target position."""
        dx = self.x - target_x
        dz = self.z - target_z
        dist = math.sqrt(dx**2 + dz**2)
        
        if dist == 0:
            # Directly on top of target, move in random direction
            angle = random.uniform(0, math.pi * 2)
            dx = math.cos(angle)
            dz = math.sin(angle)
            dist = 1
        
        # Move away at double speed
        move_dist = self.speed * 2 * dt
        new_x = self.x + (dx / dist) * move_dist
        new_z = self.z + (dz / dist) * move_dist
        
        # Check collision
        if not self.world.check_collision(new_x, new_z):
            self.x = new_x
            self.z = new_z
    
    def move_towards(self, target_x, target_z, dt):
        """Move toward target position (for returning home)."""
        dx = target_x - self.x
        dz = target_z - self.z
        dist = math.sqrt(dx**2 + dz**2)
        
        if dist == 0:
            return
        
        move_dist = self.speed * dt
        new_x = self.x + (dx / dist) * move_dist
        new_z = self.z + (dz / dist) * move_dist
        
        if not self.world.check_collision(new_x, new_z):
            self.x = new_x
            self.z = new_z
    
    def check_ray_hit(self, ray_origin, ray_dir, max_distance=500):
        """
        Check if ray hits this stick person (for god_killer).
        Uses cylinder collision around center point.
        
        Returns distance if hit, None otherwise.
        """
        # Vector from ray origin to stick person center
        dx = self.x - ray_origin[0]
        dy = self.y - ray_origin[1]
        dz = self.z - ray_origin[2]
        
        # Project onto ray direction
        dot = dx * ray_dir[0] + dy * ray_dir[1] + dz * ray_dir[2]
        
        if dot < 0:
            return None  # Behind camera
        
        # Closest point on ray to stick person
        closest_x = ray_origin[0] + ray_dir[0] * dot
        closest_y = ray_origin[1] + ray_dir[1] * dot
        closest_z = ray_origin[2] + ray_dir[2] * dot
        
        # Distance from stick person to closest point
        dist_x = self.x - closest_x
        dist_y = self.y - closest_y
        dist_z = self.z - closest_z
        distance_to_ray = math.sqrt(dist_x**2 + dist_y**2 + dist_z**2)
        
        # Debug first check only
        if not hasattr(self, '_debug_printed'):
            print(f"      Stick at ({int(self.x)}, {int(self.y)}, {int(self.z)})")
            print(f"      Ray origin: ({int(ray_origin[0])}, {int(ray_origin[1])}, {int(ray_origin[2])})")
            print(f"      Distance to ray: {distance_to_ray:.1f} (threshold: 50)")
            self._debug_printed = True
        
        # Hit if ray passes within stick person radius (treat as cylinder)
        hit_radius = 50  # Larger hit detection - easier to click
        if distance_to_ray < hit_radius and dot < max_distance:
            return dot
        return None
    
    def render(self, surface, camera):
        """
        Render stick person as 3D line segments.
        Only renders if not occluded by walls.
        """
        if self.state == "dead":
            return
        
        # Check if occluded by walls
        if not self._check_line_of_sight(camera, self.world):
            return
        
        # Define stick figure geometry in local space
        # Head
        head_y = self.y + self.height
        
        # Body
        body_top_y = head_y - self.head_radius
        body_bottom_y = body_top_y - self.body_length
        
        # Arms
        arm_y = body_top_y - 5
        
        # Legs
        leg_top_y = body_bottom_y
        leg_bottom_y = leg_top_y - self.leg_length
        
        # Color based on state
        if self.state == "flee":
            color = (255, 100, 100)  # Reddish when scared
        else:
            color = (200, 200, 200)  # Normal gray
        
        # Draw all line segments
        segments = [
            # Body (vertical line)
            ((self.x, body_top_y, self.z), (self.x, body_bottom_y, self.z)),
            
            # Arms (horizontal line)
            ((self.x - self.arm_length, arm_y, self.z), 
             (self.x + self.arm_length, arm_y, self.z)),
            
            # Left leg
            ((self.x, leg_top_y, self.z), 
             (self.x - 10, leg_bottom_y, self.z)),
            
            # Right leg
            ((self.x, leg_top_y, self.z), 
             (self.x + 10, leg_bottom_y, self.z)),
        ]
        
        # Draw each segment
        for start, end in segments:
            self._draw_line_3d(surface, camera, start, end, color)
        
        # Draw head as circle (billboard style for simplicity)
        self._draw_head(surface, camera, self.x, head_y, self.z, color)
    
    def _draw_line_3d(self, surface, camera, start, end, color):
        """Draw a 3D line segment."""
        # Transform both endpoints to camera space
        cam_start = camera.world_to_camera(start[0], start[1], start[2])
        cam_end = camera.world_to_camera(end[0], end[1], end[2])
        
        # Skip if both behind camera
        if cam_start[2] <= 1 and cam_end[2] <= 1:
            return
        
        # Project to screen
        screen_start = camera.project(cam_start)
        screen_end = camera.project(cam_end)
        
        if screen_start is None or screen_end is None:
            return
        
        # Draw line
        pygame.draw.line(surface, color, screen_start, screen_end, 2)
    
    def _draw_head(self, surface, camera, x, y, z, color):
        """Draw head as a circle billboard."""
        # Transform to camera space
        cam_x, cam_y, cam_z = camera.world_to_camera(x, y, z)
        
        if cam_z <= 1:
            return
        
        # Project to screen
        screen_pos = camera.project((cam_x, cam_y, cam_z))
        if screen_pos is None:
            return
        
        # Head size in screen space (perspective correct)
        aspect = camera.height / camera.width
        FOV_ANGLE = 90
        focal_length = (camera.width * 0.5) / math.tan(math.radians(FOV_ANGLE * 0.5))
        screen_radius = int((self.head_radius / cam_z) * focal_length)
        screen_radius = max(3, screen_radius)  # Minimum size
        
        # Draw filled circle
        pygame.draw.circle(surface, color, 
                          (int(screen_pos[0]), int(screen_pos[1])), 
                          screen_radius)
        
        # Draw outline
        pygame.draw.circle(surface, (255, 255, 255), 
                          (int(screen_pos[0]), int(screen_pos[1])), 
                          screen_radius, 1)
    
    def _check_line_of_sight(self, camera, world):
        """
        Check if stick person is visible (not behind walls).
        Returns True if visible, False if occluded.
        """
        from raycasting import ray_intersects_triangle
        from config import PILLAR_SPACING, WALL_THICKNESS, PILLAR_SIZE, get_scaled_wall_height, get_scaled_floor_y
        
        # Ray from camera to stick person center
        cam_x, cam_y, cam_z = camera.x_s, camera.y_s, camera.z_s
        stick_y = self.y + self.height / 2  # Center of stick person
        
        dx = self.x - cam_x
        dy = stick_y - cam_y
        dz = self.z - cam_z
        distance = math.sqrt(dx*dx + dy*dy + dz*dz)
        
        if distance < 0.001:
            return True
        
        # Normalized direction
        ray_dir = (dx/distance, dy/distance, dz/distance)
        ray_origin = (cam_x, cam_y, cam_z)
        
        h = get_scaled_wall_height()
        floor_y = get_scaled_floor_y()
        
        # Check walls between camera and stick person
        min_x = min(cam_x, self.x)
        max_x = max(cam_x, self.x)
        min_z = min(cam_z, self.z)
        max_z = max(cam_z, self.z)
        
        check_range = PILLAR_SPACING
        start_x = int((min_x - check_range) // PILLAR_SPACING) * PILLAR_SPACING
        end_x = int((max_x + check_range) // PILLAR_SPACING) * PILLAR_SPACING
        start_z = int((min_z - check_range) // PILLAR_SPACING) * PILLAR_SPACING
        end_z = int((max_z + check_range) // PILLAR_SPACING) * PILLAR_SPACING
        
        # Tolerance - stick person needs to be well behind wall to be occluded
        occlusion_tolerance = 30
        
        for px in range(start_x, end_x + PILLAR_SPACING, PILLAR_SPACING):
            for pz in range(start_z, end_z + PILLAR_SPACING, PILLAR_SPACING):
                # Check horizontal walls
                if world.has_wall_between(px, pz, px + PILLAR_SPACING, pz):
                    wall_key = tuple(sorted([(px, pz), (px + PILLAR_SPACING, pz)]))
                    if not world.is_wall_destroyed(wall_key):
                        half_thick = WALL_THICKNESS / 2
                        z = pz
                        x1, x2 = px, px + PILLAR_SPACING
                        
                        # Front face
                        v0 = (x1, h, z + half_thick)
                        v1 = (x2, h, z + half_thick)
                        v2 = (x2, floor_y, z + half_thick)
                        v3 = (x1, floor_y, z + half_thick)
                        
                        for tri in [(v0, v1, v2), (v0, v2, v3)]:
                            hit = ray_intersects_triangle(ray_origin, ray_dir, *tri)
                            if hit and hit[0] < distance - occlusion_tolerance:
                                return False
                
                # Check vertical walls
                if world.has_wall_between(px, pz, px, pz + PILLAR_SPACING):
                    wall_key = tuple(sorted([(px, pz), (px, pz + PILLAR_SPACING)]))
                    if not world.is_wall_destroyed(wall_key):
                        half_thick = WALL_THICKNESS / 2
                        x = px
                        z1, z2 = pz, pz + PILLAR_SPACING
                        
                        # Front face
                        v0 = (x + half_thick, h, z1)
                        v1 = (x + half_thick, h, z2)
                        v2 = (x + half_thick, floor_y, z2)
                        v3 = (x + half_thick, floor_y, z1)
                        
                        for tri in [(v0, v1, v2), (v0, v2, v3)]:
                            hit = ray_intersects_triangle(ray_origin, ray_dir, *tri)
                            if hit and hit[0] < distance - occlusion_tolerance:
                                return False
        
        return True


class StickPersonManager:
    """Manages all stick people with streaming generation."""
    
    def __init__(self, world, world_seed):
        self.world = world
        self.world_seed = world_seed
        self.stick_people = {}  # (grid_x, grid_z) -> StickPerson
        self.erased_positions = set()  # Track positions where stick people were erased
        
        # Streaming settings
        self.spawn_spacing = PILLAR_SPACING * 8  # ~1 per 8 rooms = very sparse
        self.generation_radius = 2000  # Generate within this distance
        self.cleanup_radius = 2500  # Remove beyond this distance
        
        print(f"🚶 StickPersonManager initialized")
        print(f"   Spawn spacing: {self.spawn_spacing}")
        print(f"   Generation radius: {self.generation_radius}")
        print(f"   World seed: {self.world_seed}")
        
    def _get_spawn_position(self, grid_x, grid_z):
        """Deterministically calculate spawn position for a grid cell."""
        from config import get_scaled_floor_y
        
        # Use seed + position for deterministic randomness
        seed = self.world_seed + grid_x * 73856093 + grid_z * 19349663
        rng = random.Random(seed)
        
        # Random offset within the grid cell
        offset_x = rng.uniform(-self.spawn_spacing * 0.3, self.spawn_spacing * 0.3)
        offset_z = rng.uniform(-self.spawn_spacing * 0.3, self.spawn_spacing * 0.3)
        
        x = grid_x + offset_x
        z = grid_z + offset_z
        
        # Spawn at floor level - Y is at their feet
        floor_y = get_scaled_floor_y()
        y = floor_y  # Feet on floor
        
        return (x, y, z)
    
    def _should_spawn_at(self, grid_x, grid_z):
        """Deterministically decide if a stick person spawns at this grid position."""
        # Use seed for deterministic spawn chance
        seed = self.world_seed + grid_x * 73856093 + grid_z * 19349663
        rng = random.Random(seed)
        
        # Very sparse: 15% chance
        return rng.random() < 0.15
    
    def update_streaming(self, player_x, player_z):
        """
        Update which stick people exist based on player position.
        Generate nearby ones, remove far ones.
        """
        # Calculate player's grid position
        player_grid_x = int(player_x // self.spawn_spacing) * self.spawn_spacing
        player_grid_z = int(player_z // self.spawn_spacing) * self.spawn_spacing
        
        # Determine which grid cells should have stick people
        grid_radius = int(math.ceil(self.generation_radius / self.spawn_spacing))
        
        active_positions = set()
        
        for gx_offset in range(-grid_radius, grid_radius + 1):
            for gz_offset in range(-grid_radius, grid_radius + 1):
                grid_x = player_grid_x + (gx_offset * self.spawn_spacing)
                grid_z = player_grid_z + (gz_offset * self.spawn_spacing)
                
                # Check distance
                dx = grid_x - player_x
                dz = grid_z - player_z
                dist = math.sqrt(dx**2 + dz**2)
                
                if dist <= self.generation_radius:
                    key = (grid_x, grid_z)
                    active_positions.add(key)
                    
                    # Don't spawn if this position was erased before
                    if key in self.erased_positions:
                        continue
                    
                    # Spawn if doesn't exist and should spawn
                    if key not in self.stick_people and self._should_spawn_at(grid_x, grid_z):
                        x, y, z = self._get_spawn_position(grid_x, grid_z)
                        self.stick_people[key] = StickPerson(x, y, z, self.world)
        
        # Remove stick people that are too far away
        keys_to_remove = []
        for key in self.stick_people.keys():
            if key not in active_positions:
                grid_x, grid_z = key
                dx = grid_x - player_x
                dz = grid_z - player_z
                if math.sqrt(dx**2 + dz**2) > self.cleanup_radius:
                    keys_to_remove.append(key)
        
        for key in keys_to_remove:
            del self.stick_people[key]
    
    def update(self, dt, player_x, player_z, voice_sounds=None):
        """
        Update all active stick people.
        
        Args:
            dt: Delta time
            player_x, player_z: Player position
            voice_sounds: Dict of voice sound effects (optional)
        """
        # Update streaming (generation/cleanup)
        self.update_streaming(player_x, player_z)
        
        # Update all living stick people
        active_count = 0
        for stick in self.stick_people.values():
            if stick.state != "dead":
                stick.update(dt, player_x, player_z, voice_sounds)
                active_count += 1
        
        # Debug output every 5 seconds
        if not hasattr(self, '_debug_timer'):
            self._debug_timer = 0
        self._debug_timer += dt
        if self._debug_timer > 5.0:
            print(f"🚶 Stick people status: {active_count} active, {len(self.stick_people)} total spawned")
            self._debug_timer = 0
    
    def render(self, surface, camera):
        """Render all stick people (back to front for proper ordering)."""
        # Collect stick people with distances
        sticks_with_dist = []
        for stick in self.stick_people.values():
            if stick.state != "dead":
                dx = stick.x - camera.x_s
                dz = stick.z - camera.z_s
                dist = math.sqrt(dx**2 + dz**2)
                sticks_with_dist.append((dist, stick))
        
        # Sort by distance (far to near)
        sticks_with_dist.sort(reverse=True)
        
        # Render
        for _, stick in sticks_with_dist:
            stick.render(surface, camera)
    
    def find_stick_at_ray(self, ray_origin, ray_dir, max_distance=500):
        """
        Find the closest stick person hit by ray (for god_killer).
        Returns stick person instance or None.
        """
        print(f"🔍 find_stick_at_ray called - checking {len(self.stick_people)} stick people")
        
        closest_stick = None
        closest_dist = float('inf')
        
        for stick in self.stick_people.values():
            if stick.state == "dead":
                continue
            
            dist = stick.check_ray_hit(ray_origin, ray_dir, max_distance)
            if dist is not None:
                print(f"   ✅ Ray hit stick person at distance {dist:.1f}")
                if dist < closest_dist:
                    closest_dist = dist
                    closest_stick = stick
        
        if closest_stick:
            print(f"   🎯 Returning closest stick at distance {closest_dist:.1f}")
        else:
            print(f"   ❌ No stick people hit by ray")
        
        return closest_stick
    
    def erase_stick(self, stick):
        """
        Remove a stick person from the world.
        Finds the key and removes it.
        """
        print(f"🔍 Attempting to erase stick person at ({int(stick.x)}, {int(stick.z)})")
        print(f"   Total stick people: {len(self.stick_people)}")
        
        for key, s in list(self.stick_people.items()):
            if s is stick:
                print(f"   ✅ Found and erasing stick person at grid {key}")
                # Mark this position as erased so it won't respawn
                self.erased_positions.add(key)
                del self.stick_people[key]
                return True
        
        print(f"   ❌ Could not find stick person in dictionary!")
        return False
    
    def get_state_for_save(self):
        """Serialize stick people for save system."""
        return {
            'stick_people': [
                {
                    'grid_key': list(key),
                    'x': s.x,
                    'y': s.y,
                    'z': s.z,
                    'home_x': s.home_x,
                    'home_z': s.home_z,
                    'fear': s.fear,
                    'health': s.health
                }
                for key, s in self.stick_people.items() if s.state != "dead"
            ],
            'erased_positions': [list(pos) for pos in self.erased_positions]
        }
    
    def load_state(self, data):
        """Load stick people from save data."""
        self.stick_people = {}
        for stick_data in data.get('stick_people', []):
            key = tuple(stick_data['grid_key'])
            stick = StickPerson(
                stick_data['x'],
                stick_data['y'],
                stick_data['z'],
                self.world
            )
            stick.home_x = stick_data.get('home_x', stick.x)
            stick.home_z = stick_data.get('home_z', stick.z)
            stick.fear = stick_data.get('fear', 0)
            stick.health = stick_data.get('health', 100)
            self.stick_people[key] = stick
        
        # Load erased positions
        self.erased_positions = set()
        for pos in data.get('erased_positions', []):
            self.erased_positions.add(tuple(pos))
