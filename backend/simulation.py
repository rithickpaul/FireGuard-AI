import math

def simulate_spread(width, height, ignition, steps, wind_kmh,
                    humidity_pct, dryness, vegetation):
    """
    Simple stochastic-free grid simulation for a visual demo.
    Cell values: 0=unburned, 1=burning, 2=burned.
    Wind biases spread toward the right; this is illustrative only.
    """
    grid = [[0 for _ in range(width)] for _ in range(height)]
    x0, y0 = ignition
    grid[y0][x0] = 1
    burning = {(x0, y0)}
    humidity_factor = 1 - humidity_pct / 100
    base = 0.12 + 0.30 * dryness + 0.20 * vegetation + 0.18 * min(1, wind_kmh / 60)
    spread_chance = min(0.88, max(0.05, base * (0.45 + 0.55 * humidity_factor)))

    for _ in range(steps):
        new_burning = set()
        for x, y in burning:
            grid[y][x] = 2
            for dx, dy in [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,-1),(-1,1),(1,1)]:
                nx, ny = x + dx, y + dy
                if not (0 <= nx < width and 0 <= ny < height):
                    continue
                if grid[ny][nx] != 0:
                    continue
                # Directional bias toward +x, representing a simplified wind direction.
                directional = 1.35 if dx > 0 else (0.75 if dx < 0 else 1.0)
                local_chance = min(0.95, spread_chance * directional)
                # Deterministic pattern gives repeatable demo output.
                pseudo = ((nx * 17 + ny * 31 + _ * 13) % 100) / 100
                if pseudo < local_chance:
                    new_burning.add((nx, ny))
        burning = new_burning
        for x, y in burning:
            grid[y][x] = 1
        if not burning:
            break

    return grid

def recommend_resources(grid, count=4):
    """Place suggested response units near the edge of the simulated burn area."""
    burning = [(x, y) for y, row in enumerate(grid) for x, v in enumerate(row) if v in (1, 2)]
    if not burning:
        return []
    max_x = max(x for x, y in burning)
    min_x = min(x for x, y in burning)
    min_y = min(y for x, y in burning)
    max_y = max(y for x, y in burning)
    candidates = [
        {"unit": "Crew Alpha", "x": max(0, min_x - 2), "y": (min_y + max_y)//2, "purpose": "Protect western boundary"},
        {"unit": "Crew Bravo", "x": min(39, max_x + 2), "y": (min_y + max_y)//2, "purpose": "Monitor downwind edge"},
        {"unit": "Water Unit", "x": (min_x + max_x)//2, "y": max(0, min_y - 2), "purpose": "Stage near northern access"},
        {"unit": "Support Team", "x": (min_x + max_x)//2, "y": min(23, max_y + 2), "purpose": "Maintain southern safety buffer"},
    ]
    return candidates[:count]
