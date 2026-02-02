"""
Anomaly Entity System
=====================
General-purpose system for entities that violate world geometry.
Anything that exists but ISN'T a procedural wall/pillar can be erased.

Philosophy:
- World geometry = authority (walls, pillars, floor, ceiling)
- Everything else = anomaly (smiles, glitches, corrupted pixels, etc.)
- Click on empty space (not world) = erase anomalies at that ray
"""

import math
import random
import pygame
from config import get_scaled_floor_y, CAMERA_HEIGHT


class Anomaly:
    """
    A single anomaly entity - could be anything that isn't world geometry.
    Rendered as a billboard (always faces camera).
    """
    
    def __init__(self, x, y, z, size=50.0, color=(255, 255, 0)):
        """
        Args:
            x, y, z: World position
            size: Square size in world units
            color: RGB tuple
        """
        self.x = x
        self.y = y
        self.z = z
        self.size = size
        self.color = color
        
        # Hover animation
        self.hover_offset = 0.0
        self.hover_speed = 1.0
        self.hover_phase = random.uniform(0, math.pi * 2)
        
        # For raycasting collision detection
        self.half_size = size / 2
        
    def update(self, dt):
        """Update hover animation."""
        self.hover_phase += self.hover_speed * dt
        self.hover_offset = math.sin(self.hover_phase) * 5.0
        
    def get_render_y(self):
        """Get y position with hover effect."""
        return self.y + self.hover_offset
    
    def check_ray_hit(self, ray_origin, ray_dir, max_distance=100):
        """
        Check if ray hits this anomaly's billboard quad.
        Returns distance if hit, None otherwise.
        """
        y = self.get_render_y()
        
        # Vector from ray origin to anomaly center
        dx = self.x - ray_origin[0]
        dy = y - ray_origin[1]
        dz = self.z - ray_origin[2]
        
        # Project onto ray direction
        dot = dx * ray_dir[0] + dy * ray_dir[1] + dz * ray_dir[2]
        
        if dot < 0:
            return None  # Behind camera
            
        # Closest point on ray to anomaly center
        closest_x = ray_origin[0] + ray_dir[0] * dot
        closest_y = ray_origin[1] + ray_dir[1] * dot
        closest_z = ray_origin[2] + ray_dir[2] * dot
        
        # Distance from anomaly center to closest point
        dist_x = self.x - closest_x
        dist_y = y - closest_y
        dist_z = self.z - closest_z
        distance_to_ray = math.sqrt(dist_x**2 + dist_y**2 + dist_z**2)
        
        # Hit if ray passes within anomaly radius
        if distance_to_ray < self.half_size and dot < max_distance:
            return dot
        return None
        
    def render(self, surface, camera):
        """Render anomaly as billboard quad."""
        # Transform to camera space
        cam_x, cam_y, cam_z = camera.world_to_camera(self.x, self.get_render_y(), self.z)
        
        # Skip if behind camera
        if cam_z <= camera.near:
            return
            
        # Project center to screen
        center = camera.project((cam_x, cam_y, cam_z))
        if center is None:
            return
            
        cx, cy = center
        
        # Billboard size in screen space (perspective-correct)
        screen_size = (self.size / cam_z) * camera.focal_length
        half = screen_size / 2
        
        # Draw as filled rectangle
        rect = pygame.Rect(
            int(cx - half),
            int(cy - half),
            int(screen_size),
            int(screen_size)
        )
        
        pygame.draw.rect(surface, self.color, rect)
        
        # Optional: draw border for visibility
        pygame.draw.rect(surface, (255, 255, 255), rect, 1)


class AnomalyManager:
    """Manages all anomalies in the world."""
    
    def __init__(self):
        self.anomalies = []
        
    def spawn_anomaly(self, x, y, z, size=50.0, color=(255, 255, 0)):
        """Spawn a new anomaly at position."""
        anomaly = Anomaly(x, y, z, size, color)
        self.anomalies.append(anomaly)
        return anomaly
        
    def spawn_random_nearby(self, player_pos, count=1, radius=300):
        """Spawn random anomalies near player."""
        px, pz = player_pos
        for _ in range(count):
            # Random position in circle around player
            angle = random.uniform(0, math.pi * 2)
            distance = random.uniform(100, radius)
            x = px + math.cos(angle) * distance
            z = pz + math.sin(angle) * distance
            y = CAMERA_HEIGHT + random.uniform(-20, 50)
            
            self.spawn_anomaly(x, y, z)
            
    def update(self, dt):
        """Update all anomalies."""
        for anomaly in self.anomalies:
            anomaly.update(dt)
            
    def render(self, surface, camera):
        """Render all anomalies."""
        # Sort by distance for proper z-ordering
        anomalies_with_dist = []
        for anomaly in self.anomalies:
            dx = anomaly.x - camera.x_s
            dz = anomaly.z - camera.z_s
            dist = math.sqrt(dx**2 + dz**2)
            anomalies_with_dist.append((dist, anomaly))
            
        # Render far to near
        anomalies_with_dist.sort(reverse=True)
        for _, anomaly in anomalies_with_dist:
            anomaly.render(surface, camera)
            
    def find_anomaly_at_ray(self, ray_origin, ray_dir, max_distance=100):
        """
        Find the closest anomaly hit by ray.
        Returns anomaly instance or None.
        """
        closest_anomaly = None
        closest_dist = float('inf')
        
        for anomaly in self.anomalies:
            dist = anomaly.check_ray_hit(ray_origin, ray_dir, max_distance)
            if dist is not None and dist < closest_dist:
                closest_dist = dist
                closest_anomaly = anomaly
                
        return closest_anomaly
        
    def erase_anomaly(self, anomaly):
        """Remove an anomaly from the world."""
        if anomaly in self.anomalies:
            self.anomalies.remove(anomaly)
            return True
        return False
        
    def erase_at_ray(self, ray_origin, ray_dir, max_distance=100):
        """
        Erase the anomaly at the given ray (if any).
        Returns True if something was erased.
        """
        anomaly = self.find_anomaly_at_ray(ray_origin, ray_dir, max_distance)
        if anomaly:
            return self.erase_anomaly(anomaly)
        return False
        
    def get_state_for_save(self):
        """Serialize anomalies for save system."""
        return {
            'anomalies': [
                {
                    'x': a.x,
                    'y': a.y,
                    'z': a.z,
                    'size': a.size,
                    'color': list(a.color)  # Convert tuple to list for JSON
                }
                for a in self.anomalies
            ]
        }
        
    def load_state(self, data):
        """Load anomalies from save data."""
        self.anomalies = []
        for anom_data in data.get('anomalies', []):
            self.spawn_anomaly(
                anom_data['x'],
                anom_data['y'],
                anom_data['z'],
                anom_data['size'],
                tuple(anom_data['color'])
            )
