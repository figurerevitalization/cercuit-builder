import heapq
from typing import List, Tuple, Dict, Set
from core.board import Board

class Router:
    def __init__(self, board: Board):
        self.board = board
        # Represents fixed obstacles (e.g., component terminals)
        self.obstacles: Set[Tuple[int, int]] = set(board.obstacles)
        self.history_cost: Dict[Tuple[int, int], float] = {}
        self.soft_obstacles: Dict[Tuple[int, int], float] = {}
        
    def add_obstacle(self, x: int, y: int):
        self.obstacles.add((x, y))
        
    def add_soft_obstacle(self, x: int, y: int, penalty: float):
        self.soft_obstacles[(x, y)] = penalty
        
    def clear_routing(self):
        # We no longer clear history cost here, it persists across iterations
        pass
        
    def route_net(self, start: Tuple[int, int], end_or_targets, present_cost: Dict[Tuple[int, int], float]) -> List[Tuple[int, int]]:
        """
        Routes a single net using A* algorithm with PathFinder congestion costs.
        Returns a list of coordinates forming the path, or an empty list if no path is found.
        """
        if isinstance(end_or_targets, tuple):
            targets = {end_or_targets}
        else:
            targets = set(end_or_targets)
            
        if start in targets:
            return [start]
            
        def heuristic(a: Tuple[int, int]) -> float:
            return min(abs(a[0] - t[0]) + abs(a[1] - t[1]) for t in targets)
            
        open_set = []
        # (f_score, g_score, turn_count, x, y, dx, dy)
        heapq.heappush(open_set, (0, 0, 0, start[0], start[1], 0, 0))
        
        came_from = {}
        # value is (g_score, turns)
        best_costs = {(start[0], start[1], 0, 0): (0, 0)}
        
        while open_set:
            f, g, turns, cx, cy, cdx, cdy = heapq.heappop(open_set)
            
            if (cx, cy) in targets:
                # Reconstruct path
                path = [(cx, cy)]
                curr = (cx, cy, cdx, cdy)
                while curr in came_from:
                    curr = came_from[curr]
                    if path[-1] != (curr[0], curr[1]):
                        path.append((curr[0], curr[1]))
                path.reverse()
                
                # We do NOT mark path as occupied here anymore.
                # The negotiation loop handles present_cost externally.
                return path
                
            # Get neighbors (up, down, left, right)
            neighbors = [
                (cx + 1, cy, 1, 0),
                (cx - 1, cy, -1, 0),
                (cx, cy + 1, 0, 1),
                (cx, cy - 1, 0, -1)
            ]
            
            for nx, ny, ndx, ndy in neighbors:
                if not self.board.is_valid_coordinate(nx, ny):
                    continue
                # Hard obstacles cannot be crossed
                if (nx, ny) in self.obstacles and (nx, ny) not in targets:
                    continue
                    
                # PathFinder Cost calculation
                base_cost = 1
                p_cost = present_cost.get((nx, ny), 0)
                h_cost = self.history_cost.get((nx, ny), 0)
                soft_cost = self.soft_obstacles.get((nx, ny), 0)
                
                # The cost to enter this cell. 
                # Reduced p_cost/h_cost to allow jumper wires instead of massive board-wrapping detours.
                cell_cost = base_cost + p_cost * 10 + h_cost * 5 + soft_cost
                
                is_turn = 1 if (cdx, cdy) != (0, 0) and (ndx, ndy) != (cdx, cdy) else 0
                
                # Add a strong penalty for turns to force straight lines, avoiding zig-zags
                turn_penalty = is_turn * 5.0
                
                new_g = g + cell_cost + turn_penalty
                new_turns = turns + is_turn
                
                state = (nx, ny, ndx, ndy)
                
                if state not in best_costs or (new_g, new_turns) < best_costs[state]:
                    came_from[state] = (cx, cy, cdx, cdy)
                    best_costs[state] = (new_g, new_turns)
                    
                    f_score = new_g + heuristic((nx, ny))
                    heapq.heappush(open_set, (f_score, new_g, new_turns, nx, ny, ndx, ndy))
                        
        return [] # No path found
