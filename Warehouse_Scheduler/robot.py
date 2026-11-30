import numpy as np
import heapq
import node

no_pass = ["#", "D", "S", "M", "L", "1", "2", "3"]

class Robot:
    def __init__(self, x, y, id):
        self.x = x
        self.y = y
        self.id = id

        self.available = True
        self.status = "Good"
        self.degradation = 100.0
        self.task = None
        self.hasPackage = False
        self.package = None
        self.lift_time = 3.0
        self.move_time = 1.0
        self.actions = {"Up": (-1, 0), "Down": (1,0), "Left": (0,-1), "Right": (0,1)}

    # Getters
    def get_id(self):
        return self.id
    
    def get_coords(self):
        return (self.x, self.y)

    def get_available(self):
        return self.available

    def health_check(self):
        return self.degradation

    def get_task(self):
        return self.task

    def get_package(self):
        if self.hasPackage:
            return self.package

    # Setters
    def set_coords(self, x, y):
        self.x = x
        self.y = y

    def set_available(self, available):
        self.available = available

    def set_status(self, status):
        self.status = status

    def set_task(self, task):
        self.task = task

    def set_hasPackage(self, hasPackage):
        self.hasPackage = hasPackage

    def set_package(self, package):
        self.package = package
    
    # Robot functions
    def move(self, action):
        self.x += self.actions[action][0]
        self.y += self.actions[action][1]

        if self.hasPackage:
            if self.package.size == "Small":
                self.degradation -= 1.0
            if self.package.size == "Medium":
                self.degradation -= 2.0
            if self.package.size == "Large":
                self.degradation -= 3.0

    def lift(self, package):
        self.hasPackage = True
        self.package = package

        if self.package.size == "Small":
            self.degradation -= 1.0
        if self.package.size == "Medium":
            self.degradation -= 2.0
        if self.package.size == "Large":
            self.degradation -= 3.0

    def place(self):
        self.hasPackage = False
        
        if self.package.size == "Small":
            self.degradation -= 1.0
        if self.package.size == "Medium":
            self.degradation -= 2.0
        if self.package.size == "Large":
            self.degradation -= 3.0

        self.package = None

    def notify_scheduler(self):
        self.task.status = "Complete"

    @staticmethod
    def heuristic(start, goal):
        a = np.array([start[0], start[1]])
        b = np.array([goal[0], goal[1]])
        return np.sum(np.abs(a - b))

    def a_star(self, grid, task):
        # Instantiate indices
        rows = len(grid)
        cols = len(grid[0])

        # Get start and end coordinates
        start = (self.x, self.y)
        # End = package coords if !hasPackage, else package_end
        if not(self.hasPackage):
            end = task.package_start
        else:
            end = task.package_end

        # Instantiate parent map and g-score tracking for path construction
        parents = {}
        lowest_g = [[1000.0] * cols for _ in range(rows)]

        # Instantiate open and closed sets for frontier tracking and logic
        open = []
        closed = set()

        # Add start to open list
        cost = self.heuristic((self.x, self.y), end)
        start_node = node.Node(start, 0, cost)
        heapq.heappush(open, (start_node.f, start_node.coords, start_node))

        # Instantiate found boolean
        found = False

        # Search loop
        while(len(open) != 0):
            # Pick node with lowest f-score from open list
            _, _, curr_node = heapq.heappop(open)

            # Check if node is adjacent to goal
            if (self.heuristic(curr_node.coords, end) == 1):
                found = True
                break

            # Check if node already visited
            if (curr_node.coords in closed):
                continue
            else:
                closed.add(curr_node.coords)

            # For each neighbor calculate cost to that neighbor
            moves = self.actions.keys()

            for move in moves:
                nr = curr_node.coords[0] + self.actions[move][0]
                nc = curr_node.coords[1] + self.actions[move][1]
                g = curr_node.g + 1
                h = self.heuristic((nr, nc), end)

                # If path is cheaper, update neighbor cost and add to open list
                if (nr >= 0 and nr < rows and nc >= 0 and nc < cols and grid[nr][nc] not in no_pass
                    and (nr, nc) not in closed and g < lowest_g[nr][nc]):
                    lowest_g[nr][nc] = g
                    neighbor = node.Node((nr, nc), g, h)
                    parents[neighbor.coords] = curr_node.coords
                    heapq.heappush(open, (neighbor.f, neighbor.coords, neighbor))

        if found == True:
            return parents, curr_node.coords
        else:
            return {}, ()

    def build_path(self, parents, start, goal):
        path = []
        curr = goal

        # Reverse action dictionary for coordinate-to-command lookup
        moves = {v: k for k, v in self.actions.items()}

        # Backtrack from stopping position to robot start
        while curr != start:
            if curr not in parents:
                return []
            prev = parents[curr]
            transform_x = curr[0] - prev[0]
            transform_y = curr[1] - prev[1]
            path.append(moves[(transform_x, transform_y)])
            curr = prev

        # Put movement commands in execution order
        path.reverse()

        # Append package interaction
        if self.hasPackage:
            path.append("Place")
        else:
            path.append("Lift")

        return path