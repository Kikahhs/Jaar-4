import time
import random
import numpy as np

# travel_time is kosten matrix!
def run_VNS(demands, travel_time, n_k, Q, T=1e6, max_time=5):
    
    n = len(demands)    
    
    def calculate_route_time(route, travel_time):
    
        time = 0
        for i in range(len(route) - 1):
            time += travel_time[route[i]][route[i + 1]]
        return time
    
    
    def is_feasible(route, vehicle_capacity, demands, travel_time, T):
        total_demand = sum(demands[node] for node in route if node != 0 and node != n - 1)
        total_time = calculate_route_time(route, travel_time)
        return total_demand <= vehicle_capacity and total_time <= T
    
    def build_full_routes(vehicle_routes):
    
        full_routes = []
        for route in vehicle_routes:
            full_routes.append([0] + route + [0])
        return full_routes
    
    def initial_clustering(n, travel_time, n_k, demands, Q, T):
    
        nodes = list(range(1, n))
        np.random.shuffle(nodes)
        routes = [[] for _ in range(n_k)]
        route_demands = [0] * n_k
    
        for node in nodes:
            best_cost = float('inf')
            best_route = None
            best_position = None
            feasible_insertion_found = False
    
    
            for k in range(n_k):
                if route_demands[k] + demands[node] > Q:
                    continue
    
                for pos in range(len(routes[k]) + 1):
    
                    hypothetical_route = routes[k][:pos] + [node] + routes[k][pos:]
    
                    full_route = [0] + hypothetical_route + [0]
                    cost = calculate_route_time(full_route, travel_time)
    
                    if cost <= T:
                        if cost < best_cost:
                            best_cost = cost
                            best_route = k
                            best_position = pos
                            feasible_insertion_found = True
    
            if not feasible_insertion_found:
                for k in range(n_k):
                    if route_demands[k] + demands[node] > Q:
                        continue
    
                    for pos in range(len(routes[k]) + 1):
    
                        hypothetical_route = routes[k][:pos] + [node] + routes[k][pos:]
    
                        full_route = [0] + hypothetical_route + [0]
                        cost = calculate_route_time(full_route, travel_time)
    
    
                        if cost < best_cost:
                            best_cost = cost
                            best_route = k
                            best_position = pos
    
            if best_route is None:
                return "No feasible solution found!"
    
            routes[best_route].insert(best_position, node)
            route_demands[best_route] += demands[node]
    
        return routes
    
    def transfer_node(vehicle_routes, demands, travel_time, vehicle_capacity):
    
        best_vehicle_routes = vehicle_routes
        best_cost = float('inf')
    
        for k1 in range(len(vehicle_routes)):
            for k2 in range(len(vehicle_routes)):
                if k1 == k2 or not vehicle_routes[k1]:
                    continue
    
                for node in vehicle_routes[k1]:
    
                    new_route_k1 = [n for n in vehicle_routes[k1] if n != node]
                    new_route_k2 = vehicle_routes[k2] + [node]
    
                    full_route_k1 = [0] + new_route_k1 + [0]
                    full_route_k2 = [0] + new_route_k2 + [0]
    
                    if is_feasible(full_route_k1, vehicle_capacity, demands, travel_time, T) and is_feasible(
                            full_route_k2, vehicle_capacity, demands, travel_time, T):
    
                        current_cost = calculate_route_time(full_route_k1, travel_time) + calculate_route_time(
                            full_route_k2, travel_time)
                        if current_cost < best_cost:
                            best_vehicle_routes[k1] = new_route_k1
                            best_vehicle_routes[k2] = new_route_k2
                            best_cost = current_cost
    
        return best_vehicle_routes
    
    def two_opt_between_vehicles(vehicle_routes, travel_time, demands, Q):
    
        for k1 in range(len(vehicle_routes)):
            for k2 in range(k1 + 1, len(vehicle_routes)):
                best_cost_reduction = 0
                best_reconnection = None
    
                for i in range(len(vehicle_routes[k1]) - 1):
                    for j in range(len(vehicle_routes[k2]) - 1):
    
                        route1 = vehicle_routes[k1]
                        route2 = vehicle_routes[k2]
    
                        new_route1 = route1[:i + 1] + route2[j + 1:]
                        new_route2 = route2[:j + 1] + route1[i + 1:]
    
                        if is_feasible(new_route1, Q, demands, travel_time, T) and is_feasible(new_route2, Q, demands,
                                                                                                travel_time, T):
    
                            old_cost = calculate_route_time([0] + route1 + [0], travel_time) + \
                                       calculate_route_time([0] + route2 + [0], travel_time)
                            new_cost = calculate_route_time([0] + new_route1 + [0], travel_time) + \
                                       calculate_route_time([0] + new_route2 + [0], travel_time)
    
                            cost_reduction = old_cost - new_cost
    
                            if cost_reduction > best_cost_reduction:
                                best_cost_reduction = cost_reduction
                                best_reconnection = (new_route1, new_route2)
    
                if best_reconnection:
                    vehicle_routes[k1], vehicle_routes[k2] = best_reconnection
    
        return vehicle_routes
    
    def two_opt(route, travel_time):
    
        if isinstance(route[0], list):
            optimized_routes = []
            for sub_route in route:
                full_route = [0] + sub_route + [0]
                optimized_sub_route = two_opt(full_route, travel_time)[1:-1]
                optimized_routes.append(optimized_sub_route)
            return optimized_routes
    
        best_route = route
        best_cost = calculate_route_time(route, travel_time)
        improved = True
    
        while improved:
            improved = False
            for i in range(1, len(route) - 2):
                for j in range(i + 1, len(route) - 1):
                    new_route = best_route[:i] + best_route[i:j + 1][::-1] + best_route[j + 1:]
                    new_cost = calculate_route_time(new_route, travel_time)
                    if new_cost < best_cost:
                        best_route = new_route
                        best_cost = new_cost
                        improved = True
    
        return best_route
    
    def vns_with_2opt(demands, travel_time, n_k, Q, T):
    
        initial_routes = initial_clustering(len(travel_time), travel_time, n_k, demands, Q, T)
    
        if isinstance(initial_routes, str):
            return [], float('inf'), 0
    
        best_routes = initial_routes
        best_cost = float('inf')
        improvement = True
    
        vns_iterations = 0
        while improvement:
            vns_iterations += 1
            improvement = False
    
            current_routes = transfer_node(best_routes, demands, travel_time, Q)
    
            current_routes = two_opt_between_vehicles(current_routes, travel_time, demands, Q)
    
            current_routes = two_opt(current_routes, travel_time)
    
            full_routes = build_full_routes(current_routes)
            total_cost = sum(calculate_route_time(route, travel_time) for route in full_routes)
    
            if total_cost < best_cost:
                best_routes = current_routes
                best_cost = total_cost
                improvement = True
    
        final_routes = build_full_routes(best_routes)
        return final_routes, best_cost, vns_iterations
    
    
    def heuristic_vrp_vns(demands, travel_time, n_k, Q, T=1e6, max_time=20):
    
        best_overall_routes = None
        best_overall_cost = float('inf')
        start_time = time.time()
        initial_solution_count = 0
        total_vns_iterations = 0
    
        while time.time() - start_time < max_time:
    
            optimized_routes, total_time, vns_iterations = vns_with_2opt(demands, travel_time, n_k, Q, T)
            initial_solution_count += 1
            total_vns_iterations += vns_iterations
    
    
            feasible = all(
                is_feasible(route, Q, demands, travel_time, T=1e6) for route in optimized_routes
            )
    
    
            if feasible and total_time < best_overall_cost:
                best_overall_routes = optimized_routes
                best_overall_cost = total_time
    
        if best_overall_routes is None:
            return "No feasible solution found!" , None, initial_solution_count, total_vns_iterations
        return best_overall_routes, best_overall_cost, initial_solution_count, total_vns_iterations
    
    optimized_routes, total_time, initial_count, vns_iterations = heuristic_vrp_vns(demands, travel_time, n_k, Q, T,
                                                                                    max_time)
    
    if isinstance(optimized_routes, str):
        print(optimized_routes)
    else:
        for k, route in enumerate(optimized_routes):
            full_route = [0] + route + [0]
            route_time = calculate_route_time(full_route, travel_time)
            print(f"Vehicle {k + 1}: {route} Route time: {route_time}")
        print(f"Total Travel Time: {total_time}")
        print(f"Initial solutions generated: {initial_count}")
        print(f"Total VNS iterations: {vns_iterations}")

    return optimized_routes, total_time, initial_count, vns_iterations
    
    
    
        