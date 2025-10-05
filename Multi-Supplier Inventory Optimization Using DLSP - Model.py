from ortools.linear_solver import pywraplp # type: ignore

# Initialize the solver
solver = pywraplp.Solver.CreateSolver('CBC')
if not solver:
    raise Exception("Solver not created!")

# Constants
I = 5  # Products
J = 3  # Suppliers
T = 3  # Time periods
M = 10000  # Big M
# Parameters
demands = [
    [57, 72, 92],  # Product 1
    [90, 73, 89],  # Product 2
    [58, 95, 95],  # Product 3
    [92, 97, 53],  # Product 4
    [54, 88, 87]   # Product 5
]
purchase_costs = [
    [209, 997, 578],   # Product 1
    [719, 362, 133],   # Product 2
    [503, 582, 750],   # Product 3
    [857, 731, 589],   # Product 4
    [530, 930, 467]    # Product 5
]
holding_costs = [15, 10, 15, 18, 16]
ordering_costs = [5895, 1856, 4106]
storage_capacities = [10, 15, 20, 25, 30]
storage_limits = [3500, 4200, 6000]
init_inventory = [0] * I

# Decision variables
X = {}
Y = {}
Inv = {}

for i in range(I):
    for j in range(J):
        for t in range(T):
            X[i, j, t] = solver.NumVar(0, solver.infinity(), f'X[{i},{j},{t}]')

for j in range(J):
    for t in range(T):
        Y[j, t] = solver.BoolVar(f'Y[{j},{t}]')

for i in range(I):
    for t in range(T):
        Inv[i, t] = solver.NumVar(0, solver.infinity(), f'Inv[{i},{t}]')

# Objective function
objective = solver.Objective()

for j in range(J):
    for t in range(T):
        objective.SetCoefficient(Y[j, t], ordering_costs[j])

for i in range(I):
    for j in range(J):
        for t in range(T):
            objective.SetCoefficient(X[i, j, t], purchase_costs[i][j])

for i in range(I):
    for t in range(T):
        objective.SetCoefficient(Inv[i, t], holding_costs[i])

objective.SetMinimization()

# Constraints
# Inventory balance
for i in range(I):
    for t in range(T):
        received = solver.Sum(X[i, j, t] for j in range(J))
        if t == 0:
            solver.Add(Inv[i, t] == init_inventory[i] + received - demands[i][t])
        else:
            solver.Add(Inv[i, t] == Inv[i, t - 1] + received - demands[i][t])

# Big M constraint: link X and Y
for i in range(I):
    for j in range(J):
        for t in range(T):
            solver.Add(X[i, j, t] <= M * Y[j, t])

# Storage constraints
for t in range(T):
    solver.Add(
        solver.Sum(storage_capacities[i] * Inv[i, t] for i in range(I)) <= storage_limits[t]
    )

# Solve the problem
status = solver.Solve()

# Display the result
if status == pywraplp.Solver.OPTIMAL:
    print('Optimal solution found!')
    print(f'\nTotal Cost: ${solver.Objective().Value():.2f}')

    total_ordering = 0
    total_purchasing = 0
    total_holding = 0

    for t in range(T):
        print(f'\n--- Period {t + 1} ---')
        for j in range(J):
            if Y[j, t].solution_value() > 0.5:
                print(f'  Supplier {j + 1} - Order placed')
                total_ordering += ordering_costs[j]
        for i in range(I):
            inv = Inv[i, t].solution_value()
            print(f'  Product {i + 1} - Inventory: {inv:.2f}')
            total_holding += holding_costs[i] * inv
            for j in range(J):
                qty = X[i, j, t].solution_value()
                if qty > 0:
                    cost = purchase_costs[i][j] * qty
                    print(f'    Ordered {qty:.2f} units from Supplier {j + 1} (${cost:.2f})')
                    total_purchasing += cost

    print('\n--- Cost Breakdown ---')
    print(f'Total Ordering Cost: ${total_ordering:.2f}')
    print(f'Total Purchasing Cost: ${total_purchasing:.2f}')
    print(f'Total Holding Cost: ${total_holding:.2f}')
    print(f'Total Cost: ${solver.Objective().Value():.2f}')

else:
    print('No optimal solution found.')