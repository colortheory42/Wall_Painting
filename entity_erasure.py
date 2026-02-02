"""
Entity Erasure System
=====================
General-purpose raycasting system for erasing ANY non-world entity.

Philosophy:
- World geometry = authority (walls, pillars, floor, ceiling)
- Everything else = erasable (smiles, glitches, future entities, etc.)
- Click on empty space (not world) = check ALL entity managers and erase

This is just the targeting/erasure logic. Entities are managed by their
respective managers (SmileManager, future GlitchManager, etc.)
"""

from config import get_scaled_floor_y


def find_entity_at_ray(engine, ray_origin, ray_dir, max_distance=100):
    """
    Check all entity managers to find what's at this ray.
    Returns (entity_type, entity_instance, manager) or None.
    
    Priority order (closest first):
    1. Stick people
    2. Smile entities
    3. Future entity types can be added here
    
    Args:
        engine: BackroomsEngine instance
        ray_origin: Ray origin (x, y, z)
        ray_dir: Ray direction (normalized)
        max_distance: Max ray distance
    """
    closest_entity = None
    closest_dist = float('inf')
    closest_type = None
    closest_manager = None
    
    # Check stick people first
    if hasattr(engine, 'stick_manager'):
        floor_y = get_scaled_floor_y()
        for stick in engine.stick_manager.stick_people.values():
            if stick.state == "dead":
                continue
            # Calculate Y at center of stick person (floor + half height)
            stick_y = floor_y + stick.height / 2
            dist = _check_sphere_ray_hit(
                ray_origin, ray_dir,
                (stick.x, stick_y, stick.z),
                stick.height / 2,  # Use half height as radius
                max_distance
            )
            if dist is not None and dist < closest_dist:
                closest_dist = dist
                closest_entity = stick
                closest_type = 'stick_person'
                closest_manager = engine.stick_manager
    
    # Check smile entities
    if hasattr(engine, 'smile_manager'):
        floor_y = get_scaled_floor_y()
        for smile in engine.smile_manager.entities:
            # Smiles are always on floor, Y = floor_y + radius
            smile_y = floor_y + smile.radius
            dist = _check_sphere_ray_hit(
                ray_origin, ray_dir,
                (smile.x, smile_y, smile.z),
                smile.radius,
                max_distance
            )
            if dist is not None and dist < closest_dist:
                closest_dist = dist
                closest_entity = smile
                closest_type = 'smile'
                closest_manager = engine.smile_manager
    
    # Add more entity types here as you build them:
    # if hasattr(engine, 'glitch_manager'):
    #     for glitch in engine.glitch_manager.entities:
    #         dist = _check_sphere_ray_hit(
    #             ray_origin, ray_dir,
    #             (glitch.x, glitch.y, glitch.z),
    #             glitch.radius,
    #             max_distance
    #         )
    #         if dist is not None and dist < closest_dist:
    #             closest_dist = dist
    #             closest_entity = glitch
    #             closest_type = 'glitch'
    #             closest_manager = engine.glitch_manager
    
    if closest_entity:
        return (closest_type, closest_entity, closest_manager)
    return None


def erase_entity_at_ray(engine, ray_origin, ray_dir, max_distance=100):
    """
    Erase whatever entity is at this ray (if any).
    Returns (entity_type, True) if erased, (None, False) if nothing found.
    """
    result = find_entity_at_ray(engine, ray_origin, ray_dir, max_distance)
    if result:
        entity_type, entity, manager = result
        print(f"🎯 Found {entity_type} at ray")
        
        # Each manager handles its own removal
        if entity_type == 'stick_person':
            success = manager.erase_stick(entity)
            print(f"   Erase result: {success}")
            if success:
                return (entity_type, True)
        
        elif entity_type == 'smile':
            if entity in manager.entities:
                manager.entities.remove(entity)
                return (entity_type, True)
        
        # Add other entity types here
    
    return (None, False)


def _check_sphere_ray_hit(ray_origin, ray_dir, sphere_pos, sphere_radius, max_distance):
    """
    Sphere-ray intersection test.
    Returns distance if hit, None otherwise.
    """
    # Vector from ray origin to sphere center
    dx = sphere_pos[0] - ray_origin[0]
    dy = sphere_pos[1] - ray_origin[1]
    dz = sphere_pos[2] - ray_origin[2]
    
    # Project onto ray direction
    dot = dx * ray_dir[0] + dy * ray_dir[1] + dz * ray_dir[2]
    
    if dot < 0:
        return None  # Behind camera
    
    if dot > max_distance:
        return None  # Too far
        
    # Closest point on ray to sphere center
    closest_x = ray_origin[0] + ray_dir[0] * dot
    closest_y = ray_origin[1] + ray_dir[1] * dot
    closest_z = ray_origin[2] + ray_dir[2] * dot
    
    # Distance from sphere center to closest point
    dist_x = sphere_pos[0] - closest_x
    dist_y = sphere_pos[1] - closest_y
    dist_z = sphere_pos[2] - closest_z
    distance_to_ray = (dist_x**2 + dist_y**2 + dist_z**2) ** 0.5
    
    # Hit if ray passes within sphere radius
    if distance_to_ray < sphere_radius:
        return dot
    return None
