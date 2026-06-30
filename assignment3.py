from dearpygui import dearpygui as dpg   # type: ignore
import random
import copy
import time

class agent:
    def __init__(self, label, maxD, startingPos, description):
        self.label = label
        self.maxdepth = maxD
        self.startingPosition = startingPos
        self.description = description

        self.energy = 20
        self.actions = ['Move', 'Attack', 'Fortify', 'Wait']

        self.ownedCells = []
        self.score = 0
        
        # Transposition table only for Expert agent
        if description == "Expert":
            self.transpositionTable = TranspositionTable()
        else:
            self.transpositionTable = None

        # 2 starting units
        self.units = [startingPos, startingPos]

        # node stats
        self.totalNodes = 0
        self.totalPruned = 0

    def attack(self, cellX, cellY):
        return 0

    def fortify(self, cellX, cellY):
        return 0

class cell:
    def __init__(self, type):
        self.type = type
        self.owner = None
        self.defenseValue = self.setdefenseValue(type)

    def setdefenseValue(self, type):
        if type == 'Regular':
            return 1
        elif type == 'Fortress':
            return 2
        else:
            return 0
        

class TranspositionTable:
    EXACT = 0
    LOWER_BOUND = 1
    UPPER_BOUND = 2
    
    def __init__(self, max_size=100000):
        self.table = {}
        self.max_size = max_size
        self.hits = 0
        self.misses = 0
    
    def hash_state(self, game, depth, turn, me):
        """Create a hash for the game state"""
        state_parts = []
        
        # Grid state
        for i in range(N):
            for j in range(M):
                cell = game.grid[i][j]
                if cell.owner:
                    owner_val = ord(cell.owner)
                else:
                    owner_val = 0
                
                if cell.type == "Regular":
                    type_val = 1
                elif cell.type == "Fortress":
                    type_val = 2
                elif cell.type == "Obstacle":
                    type_val = 3
                elif cell.type == "Mine":
                    type_val = 4
                else:
                    type_val = 0
                
                state_parts.append(type_val * 1000 + owner_val * 10 + cell.defenseValue)
        
        # Agent states
        for ag in game.agents:
            state_parts.append(ag.energy)
            state_parts.append(ag.score)
            state_parts.append(len(ag.units))
            for unit_x, unit_y in ag.units:
                state_parts.append(unit_x * 100 + unit_y)
        
        # Search parameters
        state_parts.append(depth)
        state_parts.append(turn)
        state_parts.append(me)
        state_parts.append(game.round_no)
        
        return hash(tuple(state_parts))
    
    def store(self, game, depth, turn, me, value, flag, best_move=None):
        """Store a value in the transposition table"""
        state_hash = self.hash_state(game, depth, turn, me)
        
        # Check if we need to evict an entry
        if len(self.table) >= self.max_size:
            # Remove first item (simple eviction)
            first_key = next(iter(self.table))
            del self.table[first_key]
        
        # Only overwrite if new entry is from deeper search
        if state_hash in self.table:
            _, existing_depth, _, _ = self.table[state_hash]
            if existing_depth >= depth:
                return  # Keep deeper result
        
        self.table[state_hash] = (value, depth, flag, best_move)
    
    def lookup(self, game, depth, turn, me, alpha, beta):
        """Look up a state in the transposition table"""
        state_hash = self.hash_state(game, depth, turn, me)
        
        if state_hash not in self.table:
            self.misses += 1
            return None, None
        
        value, stored_depth, flag, best_move = self.table[state_hash]
        
        # Only use if stored depth is sufficient
        if stored_depth < depth:
            self.misses += 1
            return None, best_move  # Can still use best_move for ordering
        
        self.hits += 1
        
        if flag == self.EXACT:
            return value, best_move
        elif flag == self.LOWER_BOUND and value >= beta:
            return value, best_move
        elif flag == self.UPPER_BOUND and value <= alpha:
            return value, best_move
        
        # Can't use value directly, but might use best move
        return None, best_move
    
    def get_stats(self):
        """Get hit/miss statistics"""
        total = self.hits + self.misses
        hit_rate = (self.hits / total * 100) if total > 0 else 0
        return {
            'hits': self.hits,
            'misses': self.misses,
            'total': total,
            'hit_rate': hit_rate,
            'size': len(self.table)
        }
    
    def clear(self):
        """Clear the transposition table"""
        self.table.clear()
        self.hits = 0
        self.misses = 0


class GameState:
    def __init__(self, grid, agents, turn_index, round_no):
        self.grid = grid
        self.agents = agents
        self.turn_index = turn_index
        self.round_no = round_no
        self.eliminated = [False, False, False]
        self.game_over = False;

# DICE
faces = [
    (1, 0.10),
    (2, 0.10),
    (3, 0.15),
    (4, 0.08),
    (5, 0.08),
    (6, 0.12),
    (7, 0.13),
    (8, 0.13),
    (9, 0.11)
]


def roll_die():
    r = random.random()
    s = 0
    for face, prob in faces:
        s += prob
        if r <= s:
            return face
    return 9

environmental_events = [
    "supply_drop",
    "earthquake", 
    "reinforcement",
    "fog_of_war"
]

def roll_environmental():
    return random.choice(environmental_events)

minefield_probs = [
    ("safe_passage", 0.40),
    ("energy_drain", 0.30),
    ("unit_disabled", 0.20),
    ("mine_detonation", 0.10)
]

def roll_minefield():
    r = random.random()
    cumulative = 0.0
    for outcome, prob in minefield_probs:
        cumulative += prob
        if r <= cumulative:
            return outcome
    return "safe_passage"


def read_board_file(filename):
    with open(filename, "r") as f:
        lines = [line.strip() for line in f if line.strip()]

    N, M, R = map(int, lines[0].split())

    board_lines = lines[1:1 + N]

    board = []
    for row in board_lines:
        board.append(list(row))

    agent_lines = lines[1 + N:]

    agents = []
    for line in agent_lines:
        x, y = map(int, line.split())
        agents.append((x, y))

    return N, M, R, board, agents

# =========================================================
# RESULTS FILE OUTPUT
# =========================================================

move_logs = []
final_results = ""

def log_move_to_results(move_num, agent_label, agent_desc, action, target, stats, utility):
    """Log a single move to the results"""
    global move_logs
    
    action_str = action
    if action in ["Move", "Attack", "Fortify"]:
        action_str = f"{action} ({target[0]},{target[1]})"
    
    nodes = stats["nodes"]
    pruned = stats["pruned"]
    pruning_pct = (pruned / nodes * 100) if nodes > 0 else 0
    
    log_entry = f"Move {move_num} | Agent {agent_label} ({agent_desc}) | Action: {action_str}\n"
    log_entry += f"  Expectiminimax nodes explored : {nodes:,}\n"
    log_entry += f"  Nodes pruned (Alpha-Beta) : {pruned:,} ({pruning_pct:.1f}%)\n"
    log_entry += f"  Chosen action value (utility) : {utility:.2f}\n\n"
    
    move_logs.append(log_entry)
    print(log_entry)  


def write_final_results():
    """Write all results to results.txt"""
    global final_results
    global move_logs
    
    with open("results.txt", "w") as f:
        # Header
        f.write("=" * 60 + "\n")
        f.write("STOCHASTIC BATTLEFIELD GAME - RESULTS\n")
        f.write("=" * 60 + "\n\n")
        
        # Board configuration info
        f.write(f"Board Size: {N}x{M}\n")
        f.write(f"Max Rounds: {R}\n")
        f.write(f"Total Moves Played: {len(move_logs)}\n\n")
        
        # Agent configurations
        f.write("-" * 60 + "\n")
        f.write("AGENT CONFIGURATIONS\n")
        f.write("-" * 60 + "\n")
        for ag in game.agents:
            f.write(f"Agent {ag.label}: {ag.description}\n")
            f.write(f"  Max Search Depth: {ag.maxdepth}\n")
            f.write(f"  Starting Position: ({ag.startingPosition[0]}, {ag.startingPosition[1]})\n")
            tt_str = "Yes" if ag.transpositionTable is not None else "No"
            f.write(f"  Transposition Table: {tt_str}\n")
        f.write("\n")
        
        # Per-move reports
        f.write("-" * 60 + "\n")
        f.write("PER-MOVE NODE REPORTS\n")
        f.write("-" * 60 + "\n\n")
        for log in move_logs:
            f.write(log)
        
        # Final scores
        f.write("=" * 60 + "\n")
        f.write("FINAL SCORES\n")
        f.write("=" * 60 + "\n")
        for ag in game.agents:
            status = "ELIMINATED" if game.eliminated[game.agents.index(ag)] else "Active"
            f.write(f"Agent {ag.label} ({ag.description}): {ag.score} points [{status}]\n")
            f.write(f"  Energy Remaining: {ag.energy}\n")
            f.write(f"  Units Remaining: {len(ag.units)}\n")
            f.write(f"  Cells Owned: {len(ag.ownedCells)}\n")
        f.write("\n")
        
        # Winner declaration
        f.write("-" * 60 + "\n")
        f.write("WINNER\n")
        f.write("-" * 60 + "\n")
        if game.game_over:
            if game.winner is not None and game.winner >= 0:
                winner_agent = game.agents[game.winner]
                f.write(f"Winner: Agent {winner_agent.label} ({winner_agent.description})\n")
                f.write(f"Winning Score: {winner_agent.score}\n")
            else:
                f.write("No winner - all agents eliminated\n")
        else:
            # Game ended by round limit
            active_agents = [(i, game.agents[i].score) for i in range(3) if not game.eliminated[i]]
            if active_agents:
                winner_idx = max(active_agents, key=lambda x: x[1])[0]
                winner_agent = game.agents[winner_idx]
                f.write(f"Winner (by score): Agent {winner_agent.label} ({winner_agent.description})\n")
                f.write(f"Winning Score: {winner_agent.score}\n")
        f.write("\n")
        
        # Summary statistics table
        f.write("=" * 60 + "\n")
        f.write("SUMMARY STATISTICS\n")
        f.write("=" * 60 + "\n")
        f.write(f"{'Agent':<10} {'Total Nodes':<15} {'Total Pruned':<15} {'Pruning Eff.':<15}\n")
        f.write("-" * 60 + "\n")
        
        for ag in game.agents:
            total_nodes = ag.totalNodes
            total_pruned = ag.totalPruned
            efficiency = (total_pruned / total_nodes * 100) if total_nodes > 0 else 0
            f.write(f"{ag.label} ({ag.description[0]}):  {total_nodes:<14,} {total_pruned:<14,} {efficiency:<14.1f}%\n")
        
        f.write("\n")
        
        # Transposition table stats (if Expert used it)
        for ag in game.agents:
            if ag.transpositionTable is not None:
                tt_stats = ag.transpositionTable.get_stats()
                f.write("-" * 60 + "\n")
                f.write(f"TRANSPOSITION TABLE STATS - Agent {ag.label} ({ag.description})\n")
                f.write("-" * 60 + "\n")
                f.write(f"Total Lookups: {tt_stats['total']:,}\n")
                f.write(f"Cache Hits: {tt_stats['hits']:,}\n")
                f.write(f"Cache Misses: {tt_stats['misses']:,}\n")
                f.write(f"Hit Rate: {tt_stats['hit_rate']:.1f}%\n")
                f.write(f"Table Size: {tt_stats['size']:,} entries\n")
                f.write("\n")
        
        # Game completion info
        f.write("=" * 60 + "\n")
        f.write(f"Game completed successfully\n")
        f.write(f"Total rounds played: {game.round_no}\n")
        f.write(f"Termination reason: ", end="")
        if game.round_no > R:
            f.write("Maximum rounds reached\n")
        elif any(game.eliminated):
            f.write("Agent(s) eliminated\n")
        else:
            f.write("Domination victory (>60% territory)\n")
        
        f.write("=" * 60 + "\n")
    
    print("\n" + "=" * 60)
    print(f"Results written to results.txt")
    print("=" * 60)


def get_action_target_string(move):
    action = move[0]
    if action == "Wait":
        return action, None
    unit = move[1]
    x = move[2]
    y = move[3]
    return action, (x, y)


# GRID
def create_grid(board_chars):
    grid = []

    for row in board_chars:
        new_row = []

        for ch in row:
            if ch == '.':
                new_row.append(cell("Regular"))
            elif ch == 'F':
                new_row.append(cell("Fortress"))
            elif ch == 'X':
                new_row.append(cell("Obstacle"))
            elif ch == 'M':
                new_row.append(cell("Mine"))

        grid.append(new_row)

    return grid

def inside(x, y):
    return x >= 0 and y >= 0 and x < N and y < M

def update_owned_cells(game):
    for ag in game.agents:
        ag.ownedCells = []

    for i in range(N):
        for j in range(M):
            owner = game.grid[i][j].owner
            if owner is not None:
                for ag in game.agents:
                    if ag.label == owner:
                        ag.ownedCells.append((i, j))


def update_scores(game):
    for ag in game.agents:
        ag.score = 0

    for i in range(N):
        for j in range(M):
            c = game.grid[i][j]
            if c.owner is not None:
                for ag in game.agents:
                    if ag.label == c.owner:
                        if c.type == "Fortress":
                            ag.score += 3
                        else:
                            ag.score += 1


def neighbours(x, y):
    arr = []
    dirs = [(-1,0),(1,0),(0,-1),(0,1)]

    for dx, dy in dirs:
        nx = x + dx
        ny = y + dy
        if inside(nx, ny):
            arr.append((nx, ny))

    return arr

def handle_minefield(game, ag, unitIndex, x, y):
    """Process minefield event when unit moves onto mine cell"""
    outcome = roll_minefield()
    
    if outcome == "safe_passage":
        # Nothing happens, unit stays on mine
        pass
        
    elif outcome == "energy_drain":
        # Lose 3 energy immediately
        ag.energy -= 3
        
    elif outcome == "unit_disabled":
        # Remove unit temporarily (mark as disabled for 2 turns)
        # You could add a disabled_units list to agent class
        if not hasattr(ag, 'disabled_units'):
            ag.disabled_units = []
        ag.disabled_units.append(unitIndex)
        
    elif outcome == "mine_detonation":
        # Mine becomes obstacle, lose 5 energy
        game.grid[x][y].type = "Obstacle"
        game.grid[x][y].defenseValue = 0
        ag.energy -= 5
        # Move unit back if it was trying to move there
        # This is tricky - you might want to prevent the move entirely


# move generate
def get_possible_actions(game, ag):

    actions = []

    if ag.energy <= 0:
        actions.append(("Wait", -1, -1, -1))
        return actions

    for u in range(len(ag.units)):
        x, y = ag.units[u]

        for nx, ny in neighbours(x, y):

            c = game.grid[nx][ny]

            if c.type == "Obstacle":
                continue

            if c.owner is None:
                actions.append(("Move", u, nx, ny))

            elif c.owner != ag.label:
                actions.append(("Attack", u, nx, ny))

            elif c.owner == ag.label:
                actions.append(("Fortify", u, nx, ny))

    actions.append(("Wait", -1, -1, -1))
    return actions


def apply_action(game, agIndex, move):
    game2 = copy.deepcopy(game)
    ag = game2.agents[agIndex]
    act = move[0]
    
    for i in range(3):
        if game.agents[i].transpositionTable is not None:
            game2.agents[i].transpositionTable = game.agents[i].transpositionTable
    
    # Agent already has no energy
    if ag.energy <= 0:
        return game2
    
    ag.energy -= 1
    
    if act == "Wait":
        return game2
        
    unitIndex = move[1]
    x = move[2]
    y = move[3]
    target = game2.grid[x][y]
    
    if act == "Move":
        if target.type == "Mine":
            handle_minefield(game2, ag, unitIndex, x, y)
            # Only proceed if unit wasn't disabled and cell still passable
            if not hasattr(ag, 'disabled_units') or unitIndex not in ag.disabled_units:
                if target.type != "Obstacle":  # Check if mine detonated
                    target.owner = ag.label
                    ag.units[unitIndex] = (x, y)
        elif target.owner is None:
            target.owner = ag.label
            ag.units[unitIndex] = (x, y)
        else:
            result = roll_die()
            resolve_attack(game2, ag, unitIndex, x, y, result)
            
    elif act == "Attack":
        result = roll_die()
        resolve_attack(game2, ag, unitIndex, x, y, result)
        
    elif act == "Fortify":
        if target.owner == ag.label and target.defenseValue < 3:
            target.defenseValue += 1
    
    # Check if this agent should be eliminated after the action
    if ag.energy <= 0:
        print(f"Agent {ag.label} has run out of energy!")
    
    update_owned_cells(game2)
    update_scores(game2)
    return game2



def apply_environmental_event(game):
    event = roll_environmental()
    
    if event == "supply_drop":
        # Random empty cell becomes fortress for 3 rounds
        empty_cells = []
        for i in range(N):
            for j in range(M):
                if game.grid[i][j].type == "Regular" and game.grid[i][j].owner is None:
                    empty_cells.append((i, j))
        
        if empty_cells:
            x, y = random.choice(empty_cells)
            game.grid[x][y].type = "Fortress"
            game.grid[x][y].defenseValue = 2
            # Store timer in game state
            if not hasattr(game, 'temp_fortresses'):
                game.temp_fortresses = []
            game.temp_fortresses.append({"pos": (x, y), "timer": 3})
    
    elif event == "earthquake":
        # Random owned cell loses 1 defense
        owned_cells = []
        for i in range(N):
            for j in range(M):
                if game.grid[i][j].owner is not None:
                    owned_cells.append((i, j))
        
        if owned_cells:
            x, y = random.choice(owned_cells)
            cell = game.grid[x][y]
            cell.defenseValue -= 1
            if cell.defenseValue <= 0:
                cell.owner = None
    
    elif event == "reinforcement":
        # Agent with lowest score gets extra unit for 2 turns
        scores = [(i, ag.score) for i, ag in enumerate(game.agents)]
        scores.sort(key=lambda x: x[1])
        lowest_agent_idx = scores[0][0]
        lowest_agent = game.agents[lowest_agent_idx]
        
        # Find adjacent empty cell to place unit
        placed = False
        for unit_x, unit_y in lowest_agent.units:
            for nx, ny in neighbours(unit_x, unit_y):
                if game.grid[nx][ny].owner is None and game.grid[nx][ny].type != "Obstacle":
                    lowest_agent.units.append((nx, ny))
                    placed = True
                    break
            if placed:
                break
        
        # If no adjacent empty cell, place at nearest owned cell
        if not placed:
            for owned_x, owned_y in lowest_agent.ownedCells:
                for nx, ny in neighbours(owned_x, owned_y):
                    if game.grid[nx][ny].owner is None and game.grid[nx][ny].type != "Obstacle":
                        lowest_agent.units.append((nx, ny))
                        placed = True
                        break
                if placed:
                    break
        
        # Store temporary unit tracking
        if not hasattr(game, 'temp_units'):
            game.temp_units = []
        game.temp_units.append({"agent": lowest_agent_idx, "timer": 2, "unit_index": len(lowest_agent.units)-1})
    
    elif event == "fog_of_war":
        game.fog_of_war = True
    
    return event 

def count_non_obstacle_cells(grid):
    count = 0
    for i in range(N):
        for j in range(M):
            if grid[i][j].type != "Obstacle":
                count += 1
    return count

def check_elimination(game):
    """Check if any agent should be eliminated and mark them"""
    for i, ag in enumerate(game.agents):
        if not game.eliminated[i]:
            # Agent loses all units
            if len(ag.units) == 0:
                game.eliminated[i] = True
                print(f"Agent {ag.label} ({ag.description}) eliminated: No units remaining")
                # Award bonus to other agents
                for j, other_ag in enumerate(game.agents):
                    if j != i and not game.eliminated[j]:
                        other_ag.score += 5  # +5 bonus for eliminating opponent
            
            # Agent runs out of energy
            elif ag.energy <= 0:
                game.eliminated[i] = True
                print(f"Agent {ag.label} ({ag.description}) eliminated: Out of energy")
                # Award bonus to other agents
                for j, other_ag in enumerate(game.agents):
                    if j != i and not game.eliminated[j]:
                        other_ag.score += 5  # +5 bonus for eliminating opponent
    
    # Check if only one agent remains
    active_agents = [i for i, eliminated in enumerate(game.eliminated) if not eliminated]
    if len(active_agents) == 1:
        return active_agents[0]  # Return winner index
    
    # Check if all agents eliminated (edge case)
    if len(active_agents) == 0:
        return -1  # No winner
    
    return None  

def check_domination_win(game):
    total_cells = count_non_obstacle_cells(game.grid)
    threshold = 0.6 * total_cells
    
    for i, ag in enumerate(game.agents):
        if not game.eliminated[i]:
            owned_count = len(ag.ownedCells)
            if owned_count > threshold:
                return i  # This agent wins by domination
    
    return None  # No domination win


def is_terminal_state(game):    
    # Condition 1: Max rounds reached
    if game.round_no > R:
        # Find agent with highest score among non-eliminated
        active_agents = [(i, game.agents[i].score) 
                        for i in range(3) 
                        if not game.eliminated[i]]
        
        if active_agents:
            # Sort by score (highest first)
            active_agents.sort(key=lambda x: x[1], reverse=True)
            winner_idx = active_agents[0][0]
            game.game_over = True
            game.winner = winner_idx
            return True
        else:
            game.game_over = True
            game.winner = None
            return True
    
    # Condition 2: Check eliminations
    elimination_winner = check_elimination(game)
    if elimination_winner is not None:
        if elimination_winner >= 0:
            game.game_over = True
            game.winner = elimination_winner
        return True
    
    # Condition 3: Domination win (60% control)
    domination_winner = check_domination_win(game)
    if domination_winner is not None:
        game.game_over = True
        game.winner = domination_winner
        print(f"Agent {game.agents[domination_winner].label} wins by controlling >60% of territory!")
        return True
    
    return False


def get_next_active_agent(game, current_turn):
    next_turn = current_turn
    for _ in range(3):  # Try all agents
        next_turn = (next_turn + 1) % 3
        if not game.eliminated[next_turn]:
            return next_turn
    return current_turn  # Shouldn't happen if game isn't over


def update_temporary_effects(game):
    if hasattr(game, 'temp_fortresses'):
        for fortress in game.temp_fortresses[:]: 
            fortress["timer"] -= 1
            if fortress["timer"] <= 0:
                x, y = fortress["pos"]
                if game.grid[x][y].type == "Fortress":
                    game.grid[x][y].type = "Regular"
                    game.grid[x][y].defenseValue = 1
                    game.grid[x][y].owner = None
                game.temp_fortresses.remove(fortress)
    
    if hasattr(game, 'temp_units'):
        for temp_unit in game.temp_units[:]:
            temp_unit["timer"] -= 1
            if temp_unit["timer"] <= 0:
                agent = game.agents[temp_unit["agent"]]
                if len(agent.units) > 2: 
                    agent.units.pop()
                game.temp_units.remove(temp_unit)
    
    # Reset fog of war
    if hasattr(game, 'fog_of_war'):
        del game.fog_of_war


#9 sided die is used to combat
#3.4.1.9
def resolve_attack(game, ag, unitIndex, x, y, die):
    c = game.grid[x][y]
    
    if die == 1 or die == 2:
        # Attack fails, lose additional energy
        ag.energy -= 1
        # Optional: Unit could be lost on critical failure
        if ag.energy <= -5:  # Very low energy - unit destroyed
            if len(ag.units) > unitIndex:
                ag.units.pop(unitIndex)
                
    elif die == 3:
        return
        
    elif die == 4 or die == 5:
        c.owner = None
        c.defenseValue = c.setdefenseValue(c.type)

    elif die == 6:
        c.owner = ag.label
        c.defenseValue = c.setdefenseValue(c.type)
        if len(ag.units) > unitIndex:
            ag.units[unitIndex] = (x, y)

    elif die == 7 or die == 8:
        c.defenseValue -= 1
        if c.defenseValue <= 0:
            c.owner = ag.label
            c.defenseValue = c.setdefenseValue(c.type)

    elif die == 9:
        c.defenseValue -= 1
        if c.defenseValue <= 0:
            c.owner = ag.label
            ag.score += 2
            c.defenseValue = c.setdefenseValue(c.type)


# evaluation
def evaluate(game, me):
    my = game.agents[me]
    
    # If I'm eliminated, return very low value
    if game.eliminated[me]:
        return -999999
    
    # Novice: greedy evaluation (score differential only)
    if my.description == "Novice":
        others = 0
        cnt = 0
        for i in range(3):
            if i != me and not game.eliminated[i]:
                others += game.agents[i].score
                cnt += 1
        if cnt == 0:
            return my.score
        return my.score - (others / cnt)
    
    # For Intermediate and Expert
    territory = len(my.ownedCells)
    energy = my.energy
    oppScore = 0
    oppEnergy = 0
    cnt = 0

    for i in range(3):
        if i != me and not game.eliminated[i]:
            oppScore += game.agents[i].score
            oppEnergy += game.agents[i].energy
            cnt += 1

    if cnt == 0:  # All others eliminated
        return my.score * 10 + territory * 2 + energy
    
    scoreDiff = my.score - (oppScore / cnt)
    energyDiff = my.energy - (oppEnergy / cnt)
    
    # Different evaluation for Expert vs Intermediate
    if my.description == "Expert":
        # Full 5-factor evaluation
        # Positional advantage: proximity to valuable cells
        position_score = 0
        for unit_x, unit_y in my.units:
            for i in range(max(0, unit_x - 2), min(N, unit_x + 3)):
                for j in range(max(0, unit_y - 2), min(M, unit_y + 3)):
                    cell = game.grid[i][j]
                    if cell.type == "Fortress" and cell.owner is None:
                        position_score += 3
                    elif cell.type == "Regular" and cell.owner is None:
                        position_score += 1
        
        # Threat assessment: enemy units near my cells
        threat_score = 0
        for owned_x, owned_y in my.ownedCells:
            for nx, ny in neighbours(owned_x, owned_y):
                cell = game.grid[nx][ny]
                if cell.owner is not None and cell.owner != my.label:
                    threat_score += 1
        
        return (scoreDiff * 5 + territory * 2 + energyDiff * 1 + position_score * 0.5 - threat_score * 0.3)
    else:
        # Intermediate: 3 factors
        return scoreDiff * 5 + territory * 2 + energyDiff

def expectiminimax(game, depth, turn, me, alpha, beta, stats):
    """Expectiminimax with transposition table support"""
    
    stats["nodes"] += 1
    
    # Get agent for transposition table check
    searching_agent = game.agents[me]
    current_agent = game.agents[turn]
    
    # Check transposition table
    tt_value = None
    tt_move = None
    if searching_agent.transpositionTable is not None:
        tt_value, tt_move = searching_agent.transpositionTable.lookup(
            game, depth, turn, me, alpha, beta
        )
        if tt_value is not None:
            return tt_value
    
    # Terminal conditions
    if depth == 0 or is_terminal_state(game):
        value = evaluate(game, me)
        # ALWAYS store terminal nodes
        if searching_agent.transpositionTable is not None:
            searching_agent.transpositionTable.store(
                game, depth, turn, me, value, TranspositionTable.EXACT
            )
        return value
    
    # Skip eliminated agents
    if game.eliminated[turn]:
        nextTurn = (turn + 1) % 3
        return expectiminimax(game, depth, nextTurn, me, alpha, beta, stats)
    
    moves = get_possible_actions(game, current_agent)
    
    # Apply move ordering
    if tt_move is not None and tt_move in moves:
        moves.remove(tt_move)
        moves.insert(0, tt_move)
    
    nextTurn = (turn + 1) % 3
    original_alpha = alpha
    original_beta = beta
    
    if turn == me:  # MAX node
        best = -999999
        best_move = moves[0] if moves else None
        
        for mv in moves:
            child = apply_action(game, turn, mv)
            # CRITICAL: Restore TT references
            child = restore_transposition_tables(game, child)
            
            # Handle combat chance nodes
            if mv[0] in ("Move", "Attack"):
                target_cell = child.grid[mv[3]][mv[2]]
                if target_cell.owner is not None and target_cell.owner != current_agent.label:
                    expected_val = 0
                    for face, prob in faces:
                        prob_child = apply_action(game, turn, mv)
                        prob_child = restore_transposition_tables(game, prob_child)
                        resolve_attack(prob_child, prob_child.agents[turn], 
                                     mv[1], mv[2], mv[3], face)
                        update_owned_cells(prob_child)
                        update_scores(prob_child)
                        child_val = expectiminimax(prob_child, depth - 1, nextTurn, 
                                                  me, alpha, beta, stats)
                        expected_val += prob * child_val
                    val = expected_val
                else:
                    val = expectiminimax(child, depth - 1, nextTurn, 
                                        me, alpha, beta, stats)
            else:
                val = expectiminimax(child, depth - 1, nextTurn, me, alpha, beta, stats)
            
            if val > best:
                best = val
                best_move = mv
            alpha = max(alpha, best)
            if beta <= alpha:
                stats["pruned"] += 1
                break
        
        # Store result
        if searching_agent.transpositionTable is not None:
            if best <= original_alpha:
                flag = TranspositionTable.UPPER_BOUND
            elif best >= beta:
                flag = TranspositionTable.LOWER_BOUND
            else:
                flag = TranspositionTable.EXACT
            searching_agent.transpositionTable.store(
                game, depth, turn, me, best, flag, best_move
            )
        
        return best
    
    else:  # MIN node
        best = 999999
        best_move = moves[0] if moves else None
        
        for mv in moves:
            child = apply_action(game, turn, mv)
            child = restore_transposition_tables(game, child)
            
            if mv[0] in ("Move", "Attack"):
                target_cell = child.grid[mv[3]][mv[2]]
                if target_cell.owner is not None and target_cell.owner != current_agent.label:
                    expected_val = 0
                    for face, prob in faces:
                        prob_child = apply_action(game, turn, mv)
                        prob_child = restore_transposition_tables(game, prob_child)
                        resolve_attack(prob_child, prob_child.agents[turn], 
                                     mv[1], mv[2], mv[3], face)
                        update_owned_cells(prob_child)
                        update_scores(prob_child)
                        child_val = expectiminimax(prob_child, depth - 1, nextTurn, 
                                                  me, alpha, beta, stats)
                        expected_val += prob * child_val
                    val = expected_val
                else:
                    val = expectiminimax(child, depth - 1, nextTurn, 
                                        me, alpha, beta, stats)
            else:
                val = expectiminimax(child, depth - 1, nextTurn, me, alpha, beta, stats)
            
            if val < best:
                best = val
                best_move = mv
            beta = min(beta, best)
            if beta <= alpha:
                stats["pruned"] += 1
                break
        
        # Store result
        if searching_agent.transpositionTable is not None:
            if best <= alpha:
                flag = TranspositionTable.UPPER_BOUND
            elif best >= original_beta:
                flag = TranspositionTable.LOWER_BOUND
            else:
                flag = TranspositionTable.EXACT
            searching_agent.transpositionTable.store(game, depth, turn, me, best, flag, best_move)
        
        return best

def choose_best_move(game):
    turn = game.turn_index
    ag = game.agents[turn]
    moves = get_possible_actions(game, ag)
    bestMove = moves[0]
    bestVal = -999999
    stats = {"nodes":0, "pruned":0}
    
    for mv in moves:
        child = apply_action(game, turn, mv)
        
        # CRITICAL FIX: Ensure TT is preserved in child state
        if ag.transpositionTable is not None:
            child.agents[turn].transpositionTable = ag.transpositionTable
        
        # Handle chance nodes for top-level moves
        if mv[0] == "Move" or mv[0] == "Attack":
            # Check if combat will occur
            target_cell = child.grid[mv[3]][mv[2]]
            if target_cell.owner is not None and target_cell.owner != ag.label:
                val = 0
                for face, prob in faces:
                    prob_child = apply_action(game, turn, mv)
                    # Preserve TT in prob_child too
                    if ag.transpositionTable is not None:
                        prob_child.agents[turn].transpositionTable = ag.transpositionTable
                    resolve_attack(prob_child, prob_child.agents[turn], mv[1], mv[2], mv[3], face)
                    update_owned_cells(prob_child)
                    update_scores(prob_child)
                    child_val = expectiminimax(prob_child, ag.maxdepth - 1, (turn + 1) % 3, turn, 
                                              -999999, 999999, stats)
                    val += prob * child_val
            else:
                val = expectiminimax(child, ag.maxdepth - 1, (turn + 1) % 3, turn, 
                                   -999999, 999999, stats)
        else:
            val = expectiminimax(child, ag.maxdepth - 1, (turn + 1) % 3, turn, 
                               -999999, 999999, stats)
        
        if val > bestVal:
            bestVal = val
            bestMove = mv
    
    ag.totalNodes += stats["nodes"]
    ag.totalPruned += stats["pruned"]
    
    # Print transposition table stats if available
    if ag.transpositionTable is not None:
        tt_stats = ag.transpositionTable.get_stats()
        if tt_stats['total'] > 0:
            print(f"  TT Stats: {tt_stats['hits']} hits / {tt_stats['misses']} misses "
                  f"({tt_stats['hit_rate']:.1f}% hit rate, {tt_stats['size']} entries)")
    
    return bestMove, bestVal, stats

def restore_transposition_tables(original_game, copied_game):
    for i in range(3):
        if original_game.agents[i].transpositionTable is not None:
            copied_game.agents[i].transpositionTable = original_game.agents[i].transpositionTable
    return copied_game
    
#///////////////////////
# GUI
cellSize = 45
moveCounter = 1

def draw_board():
    for i in range(N):
        for j in range(M):

            tag = "b_" + str(i) + "_" + str(j)
            c = game.grid[i][j]

            color = (180,180,180)   #nothing - light gray
            if c.type == "Obstacle":#obstacle is dark gray
                color = (50,50,50)

            elif c.type == "Mine":#purple
                color = (200,0,200)

            elif c.type == "Fortress":#yellow
                color = (255,200,0)

            if c.owner == 'A':#pink
                color = (255,100,100)
            elif c.owner == 'B':#green
                color = (100,255,100)
            elif c.owner == 'C':#blue
                color = (100,100,255)

            dpg.configure_item(tag, fill=color)


def update_info():
    txt = ""

    for i, ag in enumerate(game.agents):
        txt += ag.label + " | "
        txt += ag.description + " | "
        txt += "Score=" + str(ag.score) + " | "
        txt += "Energy=" + str(ag.energy) + " | "
        txt += "Units=" + str(len(ag.units))
        
        if ag.transpositionTable is not None:
            tt_stats = ag.transpositionTable.get_stats()
            txt += " | TT: " + str(tt_stats['size']) + " entries"
        
        if game.eliminated[i]:
            txt += " | ELIMINATED"
        
        txt += "\n"

    if game.game_over:
        txt += "\n=== GAME OVER ===\n"
        if game.winner is not None and game.winner >= 0:
            txt += "Winner: Agent " + game.agents[game.winner].label

    dpg.set_value("info", txt)

def next_move():
    global moveCounter

    # Check if game is already over
    if game.game_over:
        if game.winner is not None and game.winner >= 0:
            winner_agent = game.agents[game.winner]
            print(f"Game Over! Winner: Agent {winner_agent.label} ({winner_agent.description})")
        else:
            print("Game Over! No winner (all eliminated)")
        write_final_results()  # Write results when game ends
        return

    # Check termination conditions
    if is_terminal_state(game):
        draw_board()
        update_info()
        write_final_results()  # Write results when game ends
        return

    # Apply environmental event at start of round (before Agent A moves)
    if game.turn_index == 0 and moveCounter > 1:
        event = apply_environmental_event(game)
        print(f"Round {game.round_no} Environmental Event: {event}")
    
    # Update temporary effects
    update_temporary_effects(game)

    # Skip eliminated agents
    if game.eliminated[game.turn_index]:
        print(f"Agent {game.agents[game.turn_index].label} is eliminated, skipping turn")
        game.turn_index = get_next_active_agent(game, game.turn_index)
        if game.turn_index == 0:
            game.round_no += 1
        return

    turn = game.turn_index
    ag = game.agents[turn]
    
    # Handle disabled units
    if hasattr(ag, 'disabled_units') and ag.disabled_units:
        ag.disabled_units = []

    # Skip agent if no energy or all units disabled
    if ag.energy <= 0:
        check_elimination(game)
        game.turn_index = get_next_active_agent(game, turn)
        if game.turn_index == 0:
            game.round_no += 1
        return
        
    if hasattr(ag, 'disabled_units') and len(ag.disabled_units) == len(ag.units):
        game.turn_index = get_next_active_agent(game, turn)
        if game.turn_index == 0:
            game.round_no += 1
        return

    move, val, stats = choose_best_move(game)
    
    # Log the move to results
    action_str, target = get_action_target_string(move)
    log_move_to_results(moveCounter, ag.label, ag.description, action_str, target, stats, val)
    
    newGame = apply_action(game, turn, move)
    
    # Find next active agent
    next_turn = get_next_active_agent(newGame, turn)
    newGame.turn_index = next_turn
    
    if newGame.turn_index == 0:
        newGame.round_no += 1

    # Copy back to global game state
    game.grid = newGame.grid
    game.agents = newGame.agents
    game.turn_index = newGame.turn_index
    game.round_no = newGame.round_no
    game.eliminated = newGame.eliminated if hasattr(newGame, 'eliminated') else [False, False, False]
    
    # Copy temporary effects
    if hasattr(newGame, 'temp_fortresses'):
        game.temp_fortresses = newGame.temp_fortresses
    if hasattr(newGame, 'temp_units'):
        game.temp_units = newGame.temp_units

    draw_board()
    update_info()

    # GUI log message
    msg = "Move " + str(moveCounter)
    msg += " | Agent " + ag.label
    msg += " | Action " + move[0]
    if move[0] in ["Move", "Attack", "Fortify"]:
        msg += f" ({move[2]},{move[3]})"
    msg += " | Nodes " + str(stats["nodes"])
    msg += " | Pruned " + str(stats["pruned"])
    
    dpg.set_value("log", msg)
    
    moveCounter += 1
    
    # Check termination after move
    if is_terminal_state(game):
        print("Game has ended!")
        if game.winner is not None and game.winner >= 0:
            winner_agent = game.agents[game.winner]
            print(f"Winner: Agent {winner_agent.label} ({winner_agent.description})")
            print(f"Final Score: {winner_agent.score}")
        write_final_results()  # Write results when game ends


def run_game():
    while not game.game_over and game.round_no <= R:
        next_move()
        time.sleep(0.4)
    write_final_results()


# int main()
N, M, R, board_chars, agent_positions = read_board_file("board.txt")
grid = create_grid(board_chars)
agentA = agent('A', 2, agent_positions[0], "Expert")
agentB = agent('B', 3, agent_positions[1], "Intermediate")
agentC = agent('C', 5, agent_positions[2], "Novice")
agents = [agentA, agentB, agentC]
for i in range(3):
    x = agents[i].startingPosition[0]
    y = agents[i].startingPosition[1]
    grid[x][y].owner = agents[i].label
game = GameState(grid, agents, 0, 1)
update_owned_cells(game)
update_scores(game)

# =========================================================
# GUI START
# =========================================================
def on_window_close():
    """Callback when window is closed"""
    if not game.game_over:
        # Mark game as over by round limit
        game.game_over = True
    write_final_results()

dpg.create_context()
with dpg.window(label="Battlefield", width=1200, height=900):
    with dpg.drawlist(width=700, height=700):
        for i in range(N):
            for j in range(M):
                x1 = j * cellSize
                y1 = i * cellSize
                x2 = x1 + cellSize
                y2 = y1 + cellSize
                dpg.draw_rectangle((x1,y1),(x2,y2),
                                   color=(0,0,0),
                                   fill=(200,200,200),
                                   tag="b_" + str(i) + "_" + str(j))

    dpg.add_spacer(height=10)
    dpg.add_button(label="Next Move", callback=next_move)
    dpg.add_same_line()
    dpg.add_button(label="Run", callback=run_game)
    dpg.add_text("", tag="info")
    dpg.add_text("", tag="log")
draw_board()
update_info()
dpg.create_viewport(title="Multi-agent Battlefield", width=1200, height=900)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.start_dearpygui()
dpg.destroy_context()