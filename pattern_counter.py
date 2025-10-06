import tkinter as tk
from tkinter import ttk, messagebox
import random
from functools import lru_cache

# --- Utilities for 3x3 grid indexed 1..9 ---
coords = {
    1: (0, 0), 2: (1, 0), 3: (2, 0),
    4: (0, 1), 5: (1, 1), 6: (2, 1),
    7: (0, 2), 8: (1, 2), 9: (2, 2),
}
pos_to_index = {v: k for k, v in coords.items()}

# Precompute "skip" matrix for Android-style rule:
# skip[(a,b)] = c means moving from a to b passes over c (must be visited first)
skip = {}
def maybe_middle(a, b):
    ax, ay = coords[a]; bx, by = coords[b]
    mx, my = (ax + bx) // 2, (ay + by) // 2
    # middle must be integer coordinate and exactly midpoint AND not equal endpoints
    if (ax + bx) % 2 == 0 and (ay + by) % 2 == 0:
        if (mx, my) != coords[a] and (mx, my) != coords[b] and (mx, my) in pos_to_index:
            return pos_to_index[(mx, my)]
    return None

for a in range(1, 10):
    for b in range(1, 10):
        if a == b: continue
        m = maybe_middle(a, b)
        if m is not None:
            # but only certain "skips" are considered: e.g., 1->3 skip 2, 1->9 skip 5, etc.
            # This covers the standard Android skip cases because we used midpoint check.
            skip[(a, b)] = m

# adjacency check (8-neighborhood)
def is_adjacent(a, b):
    ax, ay = coords[a]; bx, by = coords[b]
    return max(abs(ax - bx), abs(ay - by)) == 1

# DFS enumerator for patterns given constraints
def enumerate_patterns(start=None, exact_connections=None, movement='any', order_matters=True, sample_limit=None):
    """
    start: None or integer 1..9
    exact_connections: None or integer (number of edges). If connections = c then nodes = c+1
    movement: 'any', 'adjacent', 'android'
    order_matters: if False, patterns considered as sets (unique by set of nodes)
    sample_limit: optional int to stop after collecting sample_limit patterns (still counts all)
    """
    max_nodes = 9
    if exact_connections is not None:
        target_nodes = exact_connections + 1
        if target_nodes < 1 or target_nodes > 9:
            return 0, []  # impossible
    else:
        target_nodes = None

    all_count = 0
    samples = []
    seen_sets = set()  # for order_matters == False
    visited_init = 0  # bitmask of visited nodes; bit (i-1) for node i

    def dfs(path, visited_mask):
        nonlocal all_count, samples
        # if we have a target, check length
        if target_nodes is not None:
            if len(path) == target_nodes:
                # record pattern
                if not order_matters:
                    s = tuple(sorted(path))
                    if s in seen_sets:
                        return
                    seen_sets.add(s)
                all_count += 1
                if sample_limit is None or len(samples) < sample_limit:
                    samples.append(list(path))
                return
            if len(path) > target_nodes:
                return
        else:
            # if no target, every non-empty path counts. We'll count only when path length >=1 (or maybe >=1)
            # But user likely expects to specify exact connections; if not exact, we'll count all lengths >=1 by default.
            all_count += 1
            if sample_limit is None or len(samples) < sample_limit:
                samples.append(list(path))
            # continue exploring until full length 9
        # continue adding next nodes
        for nxt in range(1, 10):
            if (visited_mask >> (nxt - 1)) & 1:
                continue  # already used
            cur = path[-1]
            # Movement rules:
            if movement == 'adjacent':
                if not is_adjacent(cur, nxt):
                    continue
            elif movement == 'android':
                if (cur, nxt) in skip:
                    middle = skip[(cur, nxt)]
                    # middle must be already visited
                    if ((visited_mask >> (middle - 1)) & 1) == 0:
                        continue
                # else allowed
            # movement == 'any' allows all unused nxt
            dfs(path + [nxt], visited_mask | (1 << (nxt - 1)))

    starts = [start] if start is not None else list(range(1, 10))
    for s in starts:
        # start path with s
        if target_nodes is None:
            # count the single-node pattern too
            if not order_matters:
                st = (s,)
                if st not in seen_sets:
                    seen_sets.add(st)
                    all_count += 1
                    if sample_limit is None or len(samples) < sample_limit:
                        samples.append([s])
            else:
                all_count += 1
                if sample_limit is None or len(samples) < sample_limit:
                    samples.append([s])
        dfs([s], 1 << (s - 1))
    return all_count, samples

# For random selection, we can generate all patterns or sample via DFS with early picking
def random_pattern(start=None, exact_connections=None, movement='any', order_matters=True):
    # Collect all patterns first (cheap: <= 362880)
    count, samples = enumerate_patterns(start, exact_connections, movement, order_matters, sample_limit=None)
    # samples in that call include many; but our enumerate returns samples during DFS but we requested no limit -> it will collect all (could be large)
    # To avoid collecting twice, we'll re-run a generator that yields patterns and pick randomly.
    patterns = []

    def dfs_collect(path, visited_mask):
        # check target
        if exact_connections is not None:
            target_nodes = exact_connections + 1
            if len(path) == target_nodes:
                if not order_matters:
                    s = tuple(sorted(path))
                    if s not in seen_sets_collect:
                        seen_sets_collect.add(s)
                        patterns.append(list(path))
                else:
                    patterns.append(list(path))
                return
            if len(path) > target_nodes:
                return
        else:
            if not order_matters:
                s = tuple(sorted(path))
                if s not in seen_sets_collect:
                    seen_sets_collect.add(s)
                    patterns.append(list(path))
            else:
                patterns.append(list(path))
        for nxt in range(1, 10):
            if (visited_mask >> (nxt - 1)) & 1:
                continue
            cur = path[-1]
            if movement == 'adjacent' and not is_adjacent(cur, nxt):
                continue
            if movement == 'android' and (cur, nxt) in skip:
                middle = skip[(cur, nxt)]
                if ((visited_mask >> (middle - 1)) & 1) == 0:
                    continue
            dfs_collect(path + [nxt], visited_mask | (1 << (nxt - 1)))

    starts = [start] if start is not None else list(range(1, 10))
    seen_sets_collect = set()
    for s in starts:
        dfs_collect([s], 1 << (s - 1))
    if not patterns:
        return None
    return random.choice(patterns)

# ---------------- GUI -----------------
class PatternApp:
    def __init__(self, root):
        self.root = root
        root.title("3×3 Pattern Counter")
        self.movement_var = tk.StringVar(value='any')
        self.start_var = tk.StringVar(value='Any')
        self.connections_var = tk.StringVar(value='Any')
        self.order_var = tk.BooleanVar(value=True)  # True -> order matters
        self.sample_limit = 30

        # Top controls
        ctrl_frame = ttk.Frame(root)
        ctrl_frame.pack(side=tk.TOP, fill=tk.X, padx=8, pady=6)

        ttk.Label(ctrl_frame, text="Start:").grid(row=0, column=0, sticky='w')
        start_choices = ['Any'] + [str(i) for i in range(1, 10)]
        self.start_cb = ttk.Combobox(ctrl_frame, values=start_choices, state='readonly', textvariable=self.start_var, width=6)
        self.start_cb.grid(row=0, column=1, padx=4)

        ttk.Label(ctrl_frame, text="Connections (edges):").grid(row=0, column=2, sticky='w', padx=(8,0))
        self.connections_entry = ttk.Entry(ctrl_frame, width=8, textvariable=self.connections_var)
        self.connections_entry.grid(row=0, column=3, padx=4)
        ttk.Label(ctrl_frame, text="(leave 'Any' for all lengths)").grid(row=0, column=4, sticky='w')

        ttk.Label(ctrl_frame, text="Movement rule:").grid(row=1, column=0, sticky='w', pady=(6,0))
        ttk.OptionMenu(ctrl_frame, self.movement_var, 'any', 'any', 'adjacent', 'android').grid(row=1, column=1, sticky='w', pady=(6,0))

        ttk.Checkbutton(ctrl_frame, text="Order matters (sequence)", variable=self.order_var).grid(row=1, column=2, columnspan=2, sticky='w', pady=(6,0))

        btn_frame = ttk.Frame(ctrl_frame)
        btn_frame.grid(row=2, column=0, columnspan=5, pady=(8,0))
        ttk.Button(btn_frame, text="Update Count", command=self.update_count).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="Generate Random Pattern", command=self.generate_random).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="Show Sample Patterns", command=self.show_samples).pack(side=tk.LEFT, padx=4)
        ttk.Button(btn_frame, text="Reset Options", command=self.reset_options).pack(side=tk.LEFT, padx=4)

        # Count display
        self.count_label = ttk.Label(root, text="Count: —", font=('TkDefaultFont', 12, 'bold'))
        self.count_label.pack(pady=(6,0))

        # Canvas for grid visualization
        self.canvas = tk.Canvas(root, width=300, height=300, bg='white')
        self.canvas.pack(padx=8, pady=8)
        self.cell_centers = {}
        self.draw_grid()

        # patterns listbox
        bottom = ttk.Frame(root)
        bottom.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        self.pattern_list = tk.Listbox(bottom, height=8)
        self.pattern_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb = ttk.Scrollbar(bottom, orient='vertical', command=self.pattern_list.yview)
        sb.pack(side=tk.LEFT, fill=tk.Y)
        self.pattern_list.config(yscrollcommand=sb.set)

        # initial count
        self.update_count()

    def draw_grid(self):
        self.canvas.delete('all')
        margin = 40
        spacing = (300 - 2 * margin) / 2
        radius = 12
        for i in range(3):
            for j in range(3):
                x = margin + spacing * i
                y = margin + spacing * j
                idx = pos_to_index[(i, j)]
                self.cell_centers[idx] = (x, y)
                self.canvas.create_oval(x - radius, y - radius, x + radius, y + radius, fill='lightgray', tags=f"dot{idx}")
                self.canvas.create_text(x, y, text=str(idx), fill='black')

    def draw_pattern(self, path):
        self.draw_grid()
        if not path:
            return
        # highlight nodes and draw lines
        for k in range(len(path)):
            i = path[k]
            x, y = self.cell_centers[i]
            self.canvas.create_oval(x - 14, y - 14, x + 14, y + 14, fill='skyblue')
            self.canvas.create_text(x, y, text=str(i), fill='black')
            if k > 0:
                px, py = self.cell_centers[path[k - 1]]
                self.canvas.create_line(px, py, x, y, width=3)

    def read_options(self):
        start_val = self.start_var.get()
        start = None if start_val == 'Any' else int(start_val)
        conn_val = self.connections_var.get().strip()
        if conn_val.lower() in ('', 'any'):
            connections = None
        else:
            try:
                connections = int(conn_val)
                if connections < 0 or connections > 8:
                    messagebox.showerror("Invalid connections", "Connections must be between 0 and 8 (or leave Any).")
                    connections = None
            except ValueError:
                messagebox.showerror("Invalid connections", "Please enter an integer for connections or 'Any'.")
                connections = None
        movement = self.movement_var.get()
        order = self.order_var.get()
        return start, connections, movement, order

    def update_count(self):
        start, connections, movement, order = self.read_options()
        self.count_label.config(text="Counting...")
        self.root.update_idletasks()
        count, _ = enumerate_patterns(start, connections, movement, order, sample_limit=5)
        self.count_label.config(text=f"Count: {count:,}")
        # clear pattern list
        self.pattern_list.delete(0, tk.END)

    def generate_random(self):
        start, connections, movement, order = self.read_options()
        pattern = random_pattern(start, connections, movement, order)
        if pattern is None:
            messagebox.showinfo("No pattern", "No pattern matches the current constraints.")
            return
        self.draw_pattern(pattern)
        self.pattern_list.delete(0, tk.END)
        self.pattern_list.insert(tk.END, "Random pattern:")
        self.pattern_list.insert(tk.END, ' -> '.join(map(str, pattern)))
        # update count too
        count, _ = enumerate_patterns(start, connections, movement, order, sample_limit=5)
        self.count_label.config(text=f"Count: {count:,}")

    def show_samples(self):
        start, connections, movement, order = self.read_options()
        count, samples = enumerate_patterns(start, connections, movement, order, sample_limit=self.sample_limit)
        self.pattern_list.delete(0, tk.END)
        self.pattern_list.insert(tk.END, f"Count: {count:,}   (showing up to {self.sample_limit})")
        for s in samples[:self.sample_limit]:
            self.pattern_list.insert(tk.END, ' -> '.join(map(str, s)))
        if samples:
            # draw first sample
            self.draw_pattern(samples[0])

    def reset_options(self):
        self.start_var.set('Any')
        self.connections_var.set('Any')
        self.movement_var.set('any')
        self.order_var.set(True)
        self.update_count()


if __name__ == '__main__':
    root = tk.Tk()
    app = PatternApp(root)
    root.mainloop()
