import time
import math
import random
import numpy as np

# travel_time is kosten matrix
def run_SA(demands, travel_time, n_k, Q, T=1e6, 
         max_iterations=10000, 
         max_restarts = 10000, 
         start_temp = 100.0, 
         end_temp = 0.01, 
         alpha = 0.999):
    
    n=len(demands)
    
    def calculate_route_time(route, travel_time):
        total = 0
        for i in range(len(route) - 1):
            total += travel_time[route[i]][route[i + 1]]
        return total
    
    
    def is_feasible(route, vehicle_capacity, demands, travel_time, T):
        total_demand = sum(demands[node] for node in route if node != 0)
        total_time = calculate_route_time(route, travel_time)
        return (total_demand <= vehicle_capacity) and (total_time <= T)
    
    
    def total_solution_time(vehicle_routes, travel_time):
        return sum(calculate_route_time(route, travel_time) for route in vehicle_routes)
    
    
    def initial_random_feasible_solution(n, n_k, Q, T, demands, travel_time, max_restarts=10000):
        start_time = time.time()
        nodes = list(range(1, n))
        iterations = 0
        for iterations in range(max_restarts):
            np.random.shuffle(nodes)
            routes = [[0, 0] for _ in range(n_k)]
            success = True
            for node in nodes:
                inserted = False
                route_indices = list(range(n_k))
                np.random.shuffle(route_indices)
                for k in route_indices:
                    for pos in range(1, len(routes[k])):
                        if node in routes[k]:
                            continue
                        candidate_route = routes[k][:pos] + [node] + routes[k][pos:]
                        if is_feasible(candidate_route, Q, demands, travel_time, T):
                            routes[k] = candidate_route
                            inserted = True
                            break
                    if inserted:
                        break
                if not inserted:
                    success = False
                    break
            if success:
                return routes, iterations + 1, time.time() - start_time
        return None, max_restarts, time.time() - start_time
    
    
    def simulated_annealing_vrp_combined(demands, travel_time, n_k, Q, T,
                                         max_iterations,
                                         start_temp,
                                         end_temp,
                                         alpha):
        n = len(demands)
        init_start = time.time()
        sa_start = 0
        total_transfer_moves = 0
        total_inter_2opt = 0
        total_intra_2opt = 0
        
        current_solution, init_iters, init_time = initial_random_feasible_solution(
            n, n_k, Q, T, demands, travel_time, max_restarts
        )
        if current_solution is None:
            return "No feasible initial solution found!", None, (init_iters, 0, 0, 0, init_time, 0)

        current_cost = total_solution_time(current_solution, travel_time)
        best_solution = [route[:] for route in current_solution]
        best_cost = current_cost
        temp = start_temp
        iteration = 0
        sa_start = time.time()
        
        while temp > end_temp and iteration < max_iterations:
            move_type = np.random.choice(['transfer', 'inter', 'intra'])
    
            if move_type == 'transfer':
                total_transfer_moves += 1
                move_accepted = False
                snapshot_solution = [r[:] for r in current_solution]
                vehicle_indices = list(range(n_k))
                np.random.shuffle(vehicle_indices)
                for k1 in vehicle_indices:
                    route1_nodes = snapshot_solution[k1][1:-1]
                    np.random.shuffle(route1_nodes)
                    for node in route1_nodes:
                        random_k2_list = list(range(n_k))
                        np.random.shuffle(random_k2_list)
                        for k2 in random_k2_list:
                            if k2 == k1:
                                continue
                            for pos in range(1, len(snapshot_solution[k2])):
                                if node in snapshot_solution[k2]:
                                    continue
                                new_solution = [r[:] for r in snapshot_solution]
                                if node in new_solution[k1]:
                                    new_solution[k1].remove(node)
                                new_solution[k2].insert(pos, node)
                                if (is_feasible(new_solution[k1], Q, demands, travel_time, T) and
                                        is_feasible(new_solution[k2], Q, demands, travel_time, T)):
                                    new_cost = total_solution_time(new_solution, travel_time)
                                    delta = new_cost - current_cost
                                    accept_prob = math.exp(-delta / temp) if delta >= 0 else 1.0
                                    if np.random.random() < accept_prob:
                                        current_solution, current_cost = new_solution, new_cost
                                        if current_cost < best_cost:
                                            best_solution, best_cost = [r[:] for r in current_solution], current_cost
                                        move_accepted = True
                                        break
                            if move_accepted:
                                break
                        if move_accepted:
                            break
                    if move_accepted:
                        break
    
            elif move_type == 'inter':
                total_inter_2opt += 1
                k1, k2 = np.random.choice(range(n_k), size=2, replace=False)
                route1 = current_solution[k1]
                route2 = current_solution[k2]
                if len(route1) >= 3 and len(route2) >= 3:
                    i = np.random.randint(1, len(route1) - 1)
                    j = np.random.randint(1, len(route2) - 1)
                    new_route1 = route1[:i + 1] + route2[j + 1:]
                    new_route2 = route2[:j + 1] + route1[i + 1:]
                    if (is_feasible(new_route1, Q, demands, travel_time, T) and
                            is_feasible(new_route2, Q, demands, travel_time, T)):
                        new_solution = [r[:] for r in current_solution]
                        new_solution[k1], new_solution[k2] = new_route1, new_route2
                        new_cost = total_solution_time(new_solution, travel_time)
                        delta = new_cost - current_cost
                        accept_prob = math.exp(-delta / temp) if delta >= 0 else 1.0
                        if np.random.random() < accept_prob:
                            current_solution, current_cost = new_solution, new_cost
                            if current_cost < best_cost:
                                best_solution, best_cost = [r[:] for r in current_solution], current_cost
    
            else:
                total_intra_2opt += 1
                k = np.random.randint(0, n_k)
                route = current_solution[k]
                if len(route) >= 4:
                    i = np.random.randint(1, len(route) - 2)
                    j = np.random.randint(i + 1, len(route) - 1)
                    new_route = route[:i] + route[i:j + 1][::-1] + route[j + 1:]
                    if is_feasible(new_route, Q, demands, travel_time, T):
                        new_solution = [r[:] for r in current_solution]
                        new_solution[k] = new_route
                        new_cost = total_solution_time(new_solution, travel_time)
                        delta = new_cost - current_cost
                        accept_prob = math.exp(-delta / temp) if delta >= 0 else 1.0
                        if np.random.random() < accept_prob:
                            current_solution, current_cost = new_solution, new_cost
                            if current_cost < best_cost:
                                best_solution, best_cost = [r[:] for r in current_solution], current_cost
    
            temp *= alpha
            iteration += 1
    
        sa_time = time.time() - sa_start
        stats = (
            init_iters,
            total_transfer_moves,
            total_inter_2opt,
            total_intra_2opt,
            init_time,
            sa_time
        )
        return best_solution, best_cost, stats
    
    
    def validate_solution(solution, demands, Q, travel_time, T):
        for i, route in enumerate(solution):
            total_demand = sum(demands[node] for node in route if node != 0)
            total_time = calculate_route_time(route, travel_time)
            if total_demand > Q:
                print(f"Vehicle {i+1} capacity violation: {total_demand} > {Q}")
            if total_time > T:
                print(f"Vehicle {i+1} time violation: {total_time:.2f} > {T}")
    
    
    def solve_vrp_combined():
        best_solution, best_cost, stats = simulated_annealing_vrp_combined(
            demands, travel_time, n_k, Q, T,
            max_iterations, start_temp, end_temp, alpha
        )
        if isinstance(best_solution, str):
            print(best_solution)
        else:
            print("Best Combined SA Solution:")
            for i, route in enumerate(best_solution):
                route_time = calculate_route_time(route, travel_time)
                print(f"Vehicle {i+1}: {route} Time: {route_time:.2f}")
            print(f"Total Travel Time: {best_cost:.2f}")
            validate_solution(best_solution, demands, Q, travel_time, T)
            print(f"Total Iterations: {stats[1]+stats[2]+stats[3]}")
            print(f"SA Runtime: {stats[5]:.2f}s")
            return best_solution
            
    best_solution = solve_vrp_combined()
    
    return best_solution


    
    
    # if __name__ == "__main__":
    #     solve_vrp_combined()
    
    
    
        