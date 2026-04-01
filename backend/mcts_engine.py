import math
import random

class MCTSNode:
    def __init__(self, location_id, parent=None):
        self.location_id = location_id
        self.parent = parent
        self.children = []
        self.visits = 0
        self.value = 0.0

class MCTSEngine:
    def __init__(self, hubs, routes, risks):
        """
        hubs: list of hub IDs
        routes: dict of (start_id, end_id) -> base_travel_time
        risks: dict of hub_id -> risk_factor (0 to 1)
        """
        self.hubs = hubs
        self.routes = routes
        self.risks = risks

    def select(self, node):
        while node.children:
            # If any child is not visited, pick it
            unvisited = [child for child in node.children if child.visits == 0]
            if unvisited:
                return random.choice(unvisited)
            # Use UCT for selection
            node = self.best_uct(node)
            if not node: break
        return node

    def expand(self, node):
        # Find possible moves from this hub
        possible_moves = [target for (start, target) in self.routes.keys() if start == node.location_id]
        existing_children = [child.location_id for child in node.children]
        
        for move in possible_moves:
            if move not in existing_children:
                new_node = MCTSNode(move, parent=node)
                node.children.append(new_node)
        
        if node.children:
            return random.choice(node.children)
        return node

    def rollout(self, node):
        current_loc = node.location_id
        cumulative_time = 0
        
        # Rollout for 5 steps or until no moves
        for _ in range(5):
            possible_moves = [target for (start, target) in self.routes.keys() if start == current_loc]
            if not possible_moves: break
            
            next_loc = random.choice(possible_moves)
            base_time = self.routes.get((current_loc, next_loc), 12)
            risk = self.risks.get(next_loc, 0.0)
            
            # Simulation: High risk hub causes high variability in arrival time
            delay_penalty = 0
            if random.random() < risk:
                delay_penalty = random.uniform(10, 50) # Heavy delay
                
            cumulative_time += (base_time + delay_penalty)
            current_loc = next_loc
            
        # Reward is inverse of time (minimize arrival time)
        return 1000.0 / (cumulative_time + 1)

    def backpropagate(self, node, value):
        while node:
            node.visits += 1
            node.value += value
            node = node.parent

    def best_uct(self, node):
        if not node.children: return None
        log_total_visits = math.log(node.visits)
        return max(node.children, key=lambda c: (c.value / c.visits) + 1.41 * math.sqrt(log_total_visits / c.visits))

    def solve(self, start_id, iterations=500):
        root = MCTSNode(start_id)
        # Force expansion at root
        self.expand(root)
        
        for _ in range(iterations):
            selected_node = self.select(root)
            if selected_node.visits > 0:
                selected_node = self.expand(selected_node)
            
            reward = self.rollout(selected_node)
            self.backpropagate(selected_node, reward)
            
        if not root.children:
            return None
            
        best_child = max(root.children, key=lambda c: c.visits)
        return best_child.location_id
