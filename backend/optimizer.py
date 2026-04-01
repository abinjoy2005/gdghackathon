from ortools.constraint_solver import routing_enums_pb2
from ortools.constraint_solver import pywrapcp

class Optimizer:
    def __init__(self, data):
        """
        data: {
            'distance_matrix': [[...], [...]],
            'num_vehicles': 4,
            'depot': 0
        }
        """
        self.data = data

    def solve(self):
        # Create Routing Index Manager
        manager = pywrapcp.RoutingIndexManager(len(self.data['distance_matrix']),
                                           self.data['num_vehicles'], self.data['depot'])

        # Create Routing Model
        routing = pywrapcp.RoutingModel(manager)

        # Create and register a transit callback
        def distance_callback(from_index, to_index):
            """Returns the distance between the two nodes."""
            # Convert from routing variable Index to distance matrix NodeIndex
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            return self.data['distance_matrix'][from_node][to_node]

        transit_callback_index = routing.RegisterTransitCallback(distance_callback)

        # Define cost of each arc
        routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

        # Add Distance constraint
        dimension_name = 'Distance'
        routing.AddDistanceDimension(
            transit_callback_index,
            0,  # no slack
            3000,  # vehicle maximum travel distance
            True,  # start cumul to zero
            dimension_name)
        distance_dimension = routing.GetDimensionOrDie(dimension_name)
        distance_dimension.SetGlobalSpanCostCoefficient(100)

        # Setting first solution heuristic
        search_parameters = pywrapcp.DefaultRoutingSearchParameters()
        search_parameters.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC)

        # Solve the problem
        solution = routing.SolveWithParameters(search_parameters)

        if solution:
            return self.get_routes(manager, routing, solution)
        return None

    def get_routes(self, manager, routing, solution):
        """Prints solution on console."""
        routes = []
        for vehicle_id in range(self.data['num_vehicles']):
            index = routing.Start(vehicle_id)
            route = []
            while not routing.IsEnd(index):
                node_index = manager.IndexToNode(index)
                route.append(node_index)
                index = solution.Value(routing.NextVar(index))
            routes.append(route)
        return routes
