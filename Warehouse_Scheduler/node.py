class Node:
    def __init__(self, coords, g, h):
        self.coords = coords
        self.g = g
        self.h = h
        self.f = self.g + self.h

    # Getters
    def get_coords(self):
        return self.coords

    def get_g(self):
        return self.g

    def get_h(self):
        return self.h

    def get_f(self):
        return self.f
