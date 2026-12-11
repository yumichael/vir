# ---
# jupyter:
#   jupytext:
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.6
#   kernelspec:
#     display_name: scratch-python-env (3.14.6.final.0)
#     language: python
#     name: python3
# ---

# %%
import numpy as np
import matplotlib.pyplot as plt


def eca_rule_lookup(rule_number):
    """Generates an Elementary Cellular Automaton (ECA) transition function from a rule number (0-255)."""
    # Create an 8-bit lookup array for neighborhood indices 0..7
    lookup = np.array([(rule_number >> i) & 1 for i in range(8)], dtype=int)

    def rule(current, left, right):
        # Convert (left, center, right) binary triplet to integer index [0..7]
        indices = (left << 2) | (current << 1) | right
        return lookup[indices]

    return rule


def run_1d_ca(rule_number, grid_size=201, steps=200, init_mode="single", seed=42):
    """Simulates a 1D CA with cyclic boundary conditions.

    init_mode: 'single' (one '1' in center) or 'random' (random 0s and 1s)
    """
    rule_func = eca_rule_lookup(rule_number)
    history = np.zeros((steps, grid_size), dtype=int)

    if init_mode == "single":
        # Single seed '1' in the middle of row 0
        history[0, grid_size // 2] = 1
    elif init_mode == "random":
        np.random.seed(seed)
        history[0] = np.random.randint(0, 2, size=grid_size)
    else:
        raise ValueError("init_mode must be 'single' or 'random'")

    for t in range(steps - 1):
        current = history[t]
        # Cyclic boundary shifts
        left = np.roll(current, 1)  # x_{i-1} (wraps index 0 to N-1)
        right = np.roll(current, -1)  # x_{i+1} (wraps index N-1 to 0)

        history[t + 1] = rule_func(current, left, right)

    return history


def plot_ca_rules(rule_list, grid_size=201, steps=200, init_mode="single", seed=42):
    """Renders space-time diagrams for any list of rule numbers side-by-side."""
    num_rules = len(rule_list)
    _fig, axes = plt.subplots(1, num_rules, figsize=(max(6 * num_rules, 40), 100), squeeze=False)

    for i, rule_num in enumerate(rule_list):
        history = run_1d_ca(rule_num, grid_size=grid_size, steps=steps, init_mode=init_mode, seed=seed)

        ax = axes[0, i]
        ax.imshow(history, cmap="binary", interpolation="nearest")

        # Add descriptive title
        subtitle = " (n=2 Cyclic CA)" if rule_num == 250 else ""
        ax.set_title(f"Rule {rule_num}{subtitle}\nInit: '{init_mode}'", fontsize=40, pad=10)
        ax.set_xlabel("Cell Position (X)")
        if i == 0:
            ax.set_ylabel("Time Step (T)")

    plt.tight_layout()
    plt.show()


# --- Execution Example ---
# Pass any list of ECA rule numbers here:
good = sorted({30, 110, 90, 45, 18, 22, 73, 75, 26, 86, 89, 101, 105, 122, 126, 146, 149, 150, 19, 225, 109})
RULES_TO_RENDER = good

# Change init_mode to "single" or "random"
plot_ca_rules(
    rule_list=RULES_TO_RENDER,
    grid_size=65,
    steps=1000,
    init_mode="random",  # Try "random" as well
    seed=42,
)

# %%
import numpy as np


def apply_elementary_rule(rule_num: int, left: int, center: int, right: int) -> int:
    """Evaluates an elementary CA lookup table for a given 3-cell neighborhood."""
    neighborhood_index = (left << 2) | (center << 1) | right
    return (rule_num >> neighborhood_index) & 1


def step_meta_ca(data: np.ndarray, rules: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Advances the 1D Meta-CA by one time step, updating both data and rules."""
    n = len(data)
    next_data = np.zeros_like(data)
    next_rules = np.copy(rules)

    for i in range(n):
        left = data[(i - 1) % n]
        center = data[i]
        right = data[(i + 1) % n]

        # 1. Update Data State using the cell's CURRENT local rule
        next_data[i] = apply_elementary_rule(rules[i], left, center, right)

        # 2. Update Rule State: Modify rule if flanked by active neighbors
        if left == 1 and right == 1:
            next_rules[i] = (rules[i] + 1) % 256

    return next_data, next_rules


def run_meta_ca(steps: int = 20, width: int = 31, initial_rule: int = 30):
    # Initialize grid: single active cell in center, uniform initial rule across space
    data = np.zeros(width, dtype=int)
    data[width // 2] = 1
    rules = np.full(width, initial_rule, dtype=int)

    print(f"Starting Meta-CA (Width: {width}, Initial Rule: {initial_rule})\n")
    print(f"{'Step':<5} | {'Data Grid (. = 0, # = 1)':<{width}} | Unique Rules Active")
    print("-" * (width + 30))

    for step in range(steps):
        grid_str = "".join("#" if x else "." for x in data)
        unique_rules = len(np.unique(rules))
        print(f"{step:<5} | {grid_str} | {unique_rules} unique rules")

        data, rules = step_meta_ca(data, rules)


if __name__ == "__main__":
    run_meta_ca(steps=100, width=240, initial_rule=90)

# %%
import matplotlib.pyplot as plt
import numpy as np


def apply_elementary_rule(rule_num: np.ndarray, left: np.ndarray, center: np.ndarray, right: np.ndarray) -> np.ndarray:
    """Evaluates elementary CA rules vectorized over array states."""
    neighborhood = (left << 2) | (center << 1) | right
    return (rule_num >> neighborhood) & 1


def run_meta_ca_simulation(steps: int = 100, width: int = 151, initial_rule: int = 30):
    # Initialize state matrices (rows = time steps, cols = spatial cells)
    data_history = np.zeros((steps, width), dtype=int)
    rule_history = np.zeros((steps, width), dtype=int)

    # Initial condition: single active cell in center, uniform initial rule
    data_history[0, width // 2] = 1
    rule_history[0, :] = initial_rule

    for t in range(steps - 1):
        curr_data = data_history[t]
        curr_rules = rule_history[t]

        left = np.roll(curr_data, 1)
        center = curr_data
        right = np.roll(curr_data, -1)

        # 1. Update Data Space using each cell's current local rule
        data_history[t + 1] = apply_elementary_rule(curr_rules, left, center, right)

        # 2. Update Rule Space: High local density induces a rule mutation (+1)
        next_rules = np.copy(curr_rules)
        mutation_mask = (left == 1) & (right == 1)
        next_rules[mutation_mask] = (next_rules[mutation_mask] + 1) % 256

        rule_history[t + 1] = next_rules

    return data_history, rule_history


# Run simulation
steps, width = 201, 201
data_hist, rule_hist = run_meta_ca_simulation(steps=steps, width=width, initial_rule=109)

# Plotting
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(40, 20), sharey=True)

# Panel 1: Data Space (Binary States)
im1 = ax1.imshow(data_hist, cmap="binary", interpolation="nearest", aspect="auto")
ax1.set_title("Data Space (Cell States s ∈ {0, 1})", fontsize=12, fontweight="bold")
ax1.set_xlabel("Spatial Index")
ax1.set_ylabel("Time Step (t)")

# Panel 2: Rule Space (Elementary Rule Number)
im2 = ax2.imshow(rule_hist, cmap="inferno", interpolation="nearest", aspect="auto")
ax2.set_title("Rule Space (Local Rule Code r ∈ [0, 255])", fontsize=12, fontweight="bold")
ax2.set_xlabel("Spatial Index")

# Colorbar for Rule Space
cbar = fig.colorbar(im2, ax=ax2, orientation="vertical", fraction=0.046, pad=0.04)
cbar.set_label("Elementary Rule Code", rotation=270, labelpad=15)

plt.tight_layout()
plt.show()

# %%
import matplotlib.animation as animation
import matplotlib.pyplot as plt
import numpy as np


def apply_elementary_rule(rule_num: np.ndarray, left: np.ndarray, center: np.ndarray, right: np.ndarray) -> np.ndarray:
    """Evaluates elementary CA rules vectorized over array states."""
    neighborhood = (left << 2) | (center << 1) | right
    return (rule_num >> neighborhood) & 1


def get_neighborhoods(data: np.ndarray, cyclic: bool) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Extracts left, center, and right neighbors with optional cyclic boundary conditions."""
    center = data
    if cyclic:
        left = np.roll(data, 1)
        right = np.roll(data, -1)
    else:
        left = np.pad(data[:-1], (1, 0), constant_values=0)
        right = np.pad(data[1:], (0, 1), constant_values=0)
    return left, center, right


def animate_meta_ca(
    steps: int = 200,
    width: int = 151,
    initial_rule: int = 30,
    cyclic: bool = True,
):
    # Initialize state matrices
    data_history = np.zeros((steps, width), dtype=int)
    rule_history = np.zeros((steps, width), dtype=int)

    # Initial condition: single active cell in center, uniform initial rule
    data_history[0, width // 2] = 1
    rule_history[0, :] = initial_rule

    # Precompute space-time history for animation
    for t in range(steps - 1):
        curr_data = data_history[t]
        curr_rules = rule_history[t]

        left, center, right = get_neighborhoods(curr_data, cyclic=cyclic)

        # 1. Data Update
        data_history[t + 1] = apply_elementary_rule(curr_rules, left, center, right)

        # 2. Rule Update (Mutation triggered when flanked by active neighbors)
        next_rules = np.copy(curr_rules)
        mutation_mask = (left == 1) & (right == 1)
        next_rules[mutation_mask] = (next_rules[mutation_mask] + 1) % 256

        rule_history[t + 1] = next_rules

    # Figure Setup
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))
    boundary_mode = "Cyclic (Toroidal)" if cyclic else "Fixed (Zero-Padded)"
    fig.suptitle(
        f"Meta-CA Dynamics ({boundary_mode} Boundaries | Initial Rule {initial_rule})",
        fontsize=14,
        fontweight="bold",
    )

    # Top Plot: Data Space
    x = np.arange(width)
    (data_line,) = ax1.plot(x, data_history[0], color="black", drawstyle="steps-mid", lw=1.5)
    ax1.set_ylim(-0.1, 1.1)
    ax1.set_xlim(0, width - 1)
    ax1.set_ylabel("Data State (0/1)")
    ax1.set_title("Data Space")
    ax1.grid(True, alpha=0.3)

    # Bottom Plot: Rule Space
    (rule_line,) = ax2.plot(x, rule_history[0], color="crimson", lw=2)
    ax2.set_ylim(-5, 260)
    ax2.set_xlim(0, width - 1)
    ax2.set_xlabel("Spatial Cell Index")
    ax2.set_ylabel("Rule Code (0-255)")
    ax2.set_title("Rule Space")
    ax2.grid(True, alpha=0.3)

    time_text = ax1.text(
        0.02,
        0.85,
        "",
        transform=ax1.transAxes,
        fontsize=11,
        bbox=dict(boxstyle="round", facecolor="white", alpha=0.8),
    )

    def update(frame):
        data_line.set_ydata(data_history[frame])
        rule_line.set_ydata(rule_history[frame])

        unique_rules = len(np.unique(rule_history[frame]))
        time_text.set_text(f"Tick: {frame}/{steps - 1}\nUnique Rules: {unique_rules}")

        return data_line, rule_line, time_text

    ani = animation.FuncAnimation(fig, update, frames=steps, interval=50, blit=True, repeat=True)

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    # Toggle cyclic=True/False to test topological wraparound vs fixed boundaries
    animate_meta_ca(steps=250, width=201, initial_rule=30, cyclic=True)

# %%
import matplotlib.pyplot as plt
import numpy as np


def apply_elementary_rule(rule_num: np.ndarray, left: np.ndarray, center: np.ndarray, right: np.ndarray) -> np.ndarray:
    """Evaluates elementary CA rules vectorized over array states."""
    neighborhood = (left << 2) | (center << 1) | right
    return (rule_num >> neighborhood) & 1


def get_neighborhoods(data: np.ndarray, cyclic: bool) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Extracts left, center, and right neighbors with optional cyclic boundary conditions."""
    center = data
    if cyclic:
        left = np.roll(data, 1)
        right = np.roll(data, -1)
    else:
        left = np.pad(data[:-1], (1, 0), constant_values=0)
        right = np.pad(data[1:], (0, 1), constant_values=0)
    return left, center, right


def run_meta_ca_simulation(
    steps: int = 120,
    width: int = 201,
    initial_rule: int = 30,
    cyclic: bool = True,
):
    # Initialize state matrices (rows = time steps, cols = spatial cells)
    data_history = np.zeros((steps, width), dtype=int)
    rule_history = np.zeros((steps, width), dtype=int)

    # Initial condition: single active cell in center, uniform initial rule
    data_history[0, width // 2] = 1
    rule_history[0, :] = initial_rule

    for t in range(steps - 1):
        curr_data = data_history[t]
        curr_rules = rule_history[t]

        left, center, right = get_neighborhoods(curr_data, cyclic=cyclic)

        # 1. Update Data Space using each cell's current local rule
        data_history[t + 1] = apply_elementary_rule(curr_rules, left, center, right)

        # 2. Update Rule Space: High local density induces a rule mutation (+1)
        next_rules = np.copy(curr_rules)
        mutation_mask = (left == 1) & (right == 1)
        next_rules[mutation_mask] = (next_rules[mutation_mask] + 1) % 256

        rule_history[t + 1] = next_rules

    return data_history, rule_history


# Parameters
steps, width = 401, 201
cyclic = True  # Set to False to disable ring topology

data_hist, rule_hist = run_meta_ca_simulation(steps=steps, width=width, initial_rule=109, cyclic=cyclic)

# Plotting
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(40, 40), sharey=True)
boundary_str = "Cyclic (Ring Array)" if cyclic else "Fixed (Zero-Padded)"

# Panel 1: Data Space (Binary States)
im1 = ax1.imshow(data_hist, cmap="binary", interpolation="nearest", aspect="auto")
ax1.set_title(
    f"Data Space [{boundary_str}]\n(Cell States s ∈ {{0, 1}})",
    fontsize=11,
    fontweight="bold",
)
ax1.set_xlabel("Spatial Index")
ax1.set_ylabel("Time Step (t)")

# Panel 2: Rule Space (Elementary Rule Number)
im2 = ax2.imshow(rule_hist, cmap="inferno", interpolation="nearest", aspect="auto")
ax2.set_title(
    f"Rule Space [{boundary_str}]\n(Local Rule Code r ∈ [0, 255])",
    fontsize=11,
    fontweight="bold",
)
ax2.set_xlabel("Spatial Index")

# Colorbar for Rule Space
cbar = fig.colorbar(im2, ax=ax2, orientation="vertical", fraction=0.046, pad=0.04)
cbar.set_label("Elementary Rule Code", rotation=270, labelpad=15)

plt.tight_layout()
plt.show()
