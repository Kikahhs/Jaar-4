from itertools import cycle
import os
import time
import requests
import matplotlib as mpl
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
import pyomo.environ as pyo
from pyomo.contrib.appsi.solvers.highs import Highs
from scipy.spatial.distance import pdist, squareform

class VRP:
    def __init__(self, distance_matrix, demands, n_vehicles, capacity):
        # variables
        self.distance_matrix = distance_matrix
        self.demands = demands
        self.n_vehicles = n_vehicles
        self.capacity = capacity
        self.model = pyo.ConcreteModel()
        self.model.V = pyo.Set(initialize=range(len(self.demands)))
        self.model.A = pyo.Set(initialize=[(i, j) for i in self.model.V for j in self.model.V if i != j])
        self.model.K = pyo.Set(initialize=range(self.n_vehicles))
        self.model.Q = pyo.Param(initialize=self.capacity)
        self.model.q = pyo.Param(self.model.V, initialize={i: d for (i, d) in enumerate(self.demands)})
        self.model.c = pyo.Param(self.model.A, initialize={(i, j): self.distance_matrix[i, j] for (i, j) in self.model.A})
        self.model.x = pyo.Var(self.model.A, self.model.K, within=pyo.Binary)
        self.model.y = pyo.Var(self.model.V, self.model.K, within=pyo.Binary)

        # constraints
        self.model.vehicle_assignment = pyo.Constraint(self.model.V, self.model.K, rule=self.vehicle_assignment) # C3
        self.model.comp_vehicle_assignment = pyo.Constraint(self.model.V, self.model.K, rule=self.comp_vehicle_assignment) # C3
        self.model.capacity_constraint = pyo.Constraint(self.model.K, rule=self.capacity_constraint) # C4
        self.model.arcs_in = pyo.Constraint(self.model.V, rule=self.arcs_in) # C5
        self.model.arcs_out = pyo.Constraint(self.model.V, rule=self.arcs_out) # C5
        self.model.subtour_elimination = pyo.ConstraintList() # C6

        # objective function
        self.model.obj = pyo.Objective(
            expr=sum(
                self.model.x[i, j, k] * self.model.c[i, j]
                for (i, j) in self.model.A
                for k in self.model.K
            ),
            sense=pyo.minimize,
        )

    # constraint function
    def vehicle_assignment(self, model, i, k):
        return sum(model.x[:, i, k]) == model.y[i, k]
    
    # constraint function
    def comp_vehicle_assignment(self, model, i, k):
        return sum(model.x[i, :, k]) == model.y[i, k]
    
    # constraint function
    def capacity_constraint(self, model, k):
        return sum(model.y[i, k] * model.q[i] for i in model.V) <= model.Q
        
    # constraint function
    def arcs_in(self, model, i):
        if i == model.V.first():
            return sum(model.x[:, i, :]) == len(model.K)
        else:
            return sum(model.x[:, i, :]) == 1.0
    
    # constraint function
    def arcs_out(self, model, i):
        if i == model.V.first():
            return sum(model.x[i, :, :]) == len(model.K)
        else:
            return sum(model.x[i, :, :]) == 1.0
    
    # constraint function
    def subtour_elimination(self, model, S, Sout, h, k):
        nodes_out = sum(model.x[i, j, k] for i in S for j in Sout)
        return model.y[h, k] <= nodes_out

    #?
    def find_arcs(self, model):
        arcs = []
        for i, j in model.A:
            for k in model.K:
                if np.isclose(model.x[i, j, k].value, 1):
                    arcs.append((i, j))
        return arcs
    
    def find_subtours(self, arcs):
        G = nx.DiGraph(arcs)
        subtours = list(nx.strongly_connected_components(G))
        return subtours
                    
    def eliminate_subtours(self, model, subtours):
        proceed = False
        for S in subtours:
            if 0 not in S:
                proceed = True
                Sout = {i for i in model.V if i not in S}
                for h in S:
                    for k in model.K:
                        model.subtour_elimination.add(
                          self.subtour_elimination(model, S, Sout, h, k)
                        )
        return proceed

    def solve_step(self, model, solver):
        sol = solver.solve(model)
        arcs = self.find_arcs(model)
        subtours = self.find_subtours(arcs)
        time.sleep(0.1)
        proceed = self.eliminate_subtours(model, subtours)
        return sol, proceed 
    
    def solve(self, model, solver):
        proceed = True
        while proceed:
            sol, proceed = self.solve_step(self.model, solver)
        return sol

    def run_solver(self):
        solver = Highs()
        solver.highs_options = {
            "log_file": "Highs.log",
            "mip_heuristic_effort": 0.2,
            "mip_detect_symmetry": True,
            "mip_rel_gap": 1e-6,
        }
        
        solution = self.solve(self.model, solver)
        return solution

    def find_tours(self):
        _ = self.run_solver()
        tours = []
        for k in self.model.K:
            node = 0
            tours.append([0])
            while True:
                for j in self.model.V:
                    if (node, j) in self.model.A:
                        if np.isclose(self.model.x[node, j, k].value, 1):
                            node = j
                            tours[-1].append(node)
                            break
                if node == 0:
                    break
        return tours


class RunVRP:
    def __init__(self, bike_type, locaties, distance_matrix, demands, capacity=240):
        self.locaties = locaties
        self.distance_matrix = distance_matrix
        self.demands = demands
        self.capacity = capacity
        self.best_solution = False

    @property
    def return_coordinates(self):
        return self.distance_matrix

    def calculate_full_truck_load(self):
        ftls = list(self.demands // self.capacity)
        return dict(zip(self.locaties, ftls))
        
    def calculate_remainder(self):
        return self.demands % self.capacity

    def calculate_remainder_dict(self):
        remainder = self.calculate_remainder()
        return dict(zip(self.locaties, remainder))

    def find_optimal_route(self):
        """
        Calculates optimal route for remainder.
        """
        remainder_demands = self.calculate_remainder()
        done = False
        n_vehicles = 1
        
        while not done:
            try:
                self.vrp = VRP(distance_matrix=self.distance_matrix, demands=remainder_demands, n_vehicles=n_vehicles, capacity=self.capacity)
                self.best_solution = self.vrp.run_solver().best_feasible_objective
                print(f'For {n_vehicles} vehicles a solution was found!')
                done = True
            except RuntimeError:
                print(f'There is no soluction for {n_vehicles} vehicle(s), adding another vehicle.')
                n_vehicles += 1

    @property
    def return_objective_result(self):
        return self.best_solution

    @property
    def return_best_tour(self):
        return self.vrp.find_tours()