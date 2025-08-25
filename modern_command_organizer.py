import os
import json
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog, scrolledtext
from collections import defaultdict
import re


class CommandNode:
    def __init__(self, name, description="", command="", is_category=False, tags=None):
        self.name = name
        self.description = description
        self.command = command
        self.is_category = is_category
        self.children = []
        self.parent = None
        self.tags = tags or []

    def add_child(self, child_node):
        child_node.parent = self
        self.children.append(child_node)

    def remove_child(self, child_node):
        if child_node in self.children:
            self.children.remove(child_node)

    def to_dict(self):
        return {
            "name": self.name,
            "description": self.description,
            "command": self.command,
            "is_category": self.is_category,
            "tags": self.tags,
            "children": [child.to_dict() for child in self.children],
        }

    @classmethod
    def from_dict(cls, data):
        node = cls(
            data["name"],
            data.get("description", ""),
            data.get("command", ""),
            data.get("is_category", False),
            data.get("tags", []),
        )
        for child_data in data.get("children", []):
            child_node = cls.from_dict(child_data)
            node.add_child(child_node)
        return node

    def __str__(self):
        return self.name


class CommandOrganizer:
    def __init__(self):
        self.root = CommandNode("Root", is_category=True)
        self.current_node = self.root
        self.all_tags = set()

    def add_node(self, name, description="", command="", is_category=False, tags=None):
        new_node = CommandNode(name, description, command, is_category, tags)
        self.current_node.add_child(new_node)

        for tag in tags or []:
            self.all_tags.add(tag)

        return new_node

    def delete_node(self, node):
        if node.parent:
            node.parent.remove_child(node)

    def find_node_by_path(self, path):
        if not path or path[0] != self.root.name:
            return None

        current = self.root
        for part in path[1:]:
            found = None
            for child in current.children:
                if child.name == part:
                    found = child
                    break
            if not found:
                return None
            current = found
        return current

    def find_nodes_by_tag(self, tag):
        results = []
        self._search_by_tag(self.root, tag, results)
        return results

    def _search_by_tag(self, node, tag, results):
        if tag in node.tags:
            results.append(node)
        for child in node.children:
            self._search_by_tag(child, tag, results)

    def search_nodes(self, query, root_node=None):
        results = []
        start_node = root_node or self.root
        self._search_nodes(start_node, query.lower(), results)
        return results

    def _search_nodes(self, node, query, results):
        if (
            query in node.name.lower()
            or query in node.description.lower()
            or query in node.command.lower()
            or any(query in tag.lower() for tag in node.tags)
        ):
            results.append(node)

        for child in node.children:
            self._search_nodes(child, query, results)

    def get_all_commands(self, root_node=None):
        commands = []
        start_node = root_node or self.root
        self._get_commands(start_node, commands)
        return commands

    def _get_commands(self, node, commands):
        if not node.is_category and node.command:
            commands.append(node)

        for child in node.children:
            self._get_commands(child, commands)

    def export_to_json(self, filename):
        data = self.root.to_dict()
        with open(filename, "w") as f:
            json.dump(data, f, indent=4)

    def import_from_json(self, filename):
        with open(filename, "r") as f:
            data = json.load(f)
        self.root = CommandNode.from_dict(data)
        self.current_node = self.root

        self.all_tags = set()
        self._collect_tags(self.root)

    def _collect_tags(self, node):
        for tag in node.tags:
            self.all_tags.add(tag)
        for child in node.children:
            self._collect_tags(child)


class ModernCommandOrganizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Modern Command Organizer")
        self.root.geometry("1400x800")

        self.bg_color = "#f5f5f5"
        self.sidebar_color = "#2c3e50"
        self.accent_color = "#3498db"
        self.highlight_color = "#e74c3c"

        self.root.configure(bg=self.bg_color)

        self.mode = "Edit"

        self.style = ttk.Style()
        self.style.theme_use("clam")

        self.style.configure(
            "Treeview",
            background="white",
            fieldbackground="white",
            foreground="black",
            font=("Segoe UI", 10),
        )
        self.style.configure(
            "Treeview.Heading",
            background=self.sidebar_color,
            foreground="white",
            font=("Segoe UI", 11, "bold"),
        )
        self.style.configure("TFrame", background=self.bg_color)
        self.style.configure("TLabel", background=self.bg_color, font=("Segoe UI", 10))
        self.style.configure("TButton", font=("Segoe UI", 10))
        self.style.configure("TCheckbutton", background=self.bg_color)
        self.style.configure("TEntry", font=("Segoe UI", 10))
        self.style.configure("TCombobox", font=("Segoe UI", 10))

        self.style.configure("Sidebar.TFrame", background=self.sidebar_color)
        self.style.configure("Sidebar.TLabel", background=self.sidebar_color, foreground="white")
        self.style.configure(
            "Sidebar.TButton", background="#34495e", foreground="white", borderwidth=0
        )
        self.style.map("Sidebar.TButton", background=[("active", "#2980b9")])

        self.style.configure("Accent.TButton", background=self.accent_color, foreground="white")
        self.style.map("Accent.TButton", background=[("active", "#2980b9")])

        self.style.configure("Copy.TButton", background="#27ae60", foreground="white")
        self.style.map("Copy.TButton", background=[("active", "#219955")])

        self.organizer = CommandOrganizer()

        self.sidebar = ttk.Frame(root, width=300, style="Sidebar.TFrame")
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y, padx=0, pady=0)
        self.sidebar.pack_propagate(False)

        self.main_area = ttk.Frame(root)
        self.main_area.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(
            self.sidebar,
            text="COMMAND ORGANIZER",
            style="Sidebar.TLabel",
            font=("Segoe UI", 12, "bold"),
        ).pack(pady=(20, 10))

        mode_frame = ttk.Frame(self.sidebar, style="Sidebar.TFrame")
        mode_frame.pack(fill=tk.X, pady=(0, 15), padx=15)

        ttk.Label(mode_frame, text="Mode:", style="Sidebar.TLabel").pack(side=tk.LEFT)
        self.mode_var = tk.StringVar(value=self.mode)
        self.mode_combo = ttk.Combobox(
            mode_frame, textvariable=self.mode_var, values=["Edit", "Copy"], state="readonly", width=10
        )
        self.mode_combo.pack(side=tk.RIGHT)
        self.mode_combo.bind("<<ComboboxSelected>>", self.on_mode_change)

        search_frame = ttk.Frame(self.sidebar, style="Sidebar.TFrame")
        search_frame.pack(fill=tk.X, pady=(0, 10), padx=15)

        ttk.Label(search_frame, text="Search:", style="Sidebar.TLabel").pack(anchor=tk.W)
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_frame, textvariable=self.search_var)
        self.search_entry.pack(fill=tk.X, pady=(5, 0))
        self.search_entry.bind("<KeyRelease>", self.on_search)

        self.context_search_var = tk.BooleanVar(value=True)
        context_check = ttk.Checkbutton(
            search_frame,
            text="Search within current section",
            variable=self.context_search_var,
            style="Sidebar.TCheckbutton",
        )
        context_check.pack(anchor=tk.W, pady=(5, 0))

        ttk.Label(search_frame, text="Filter by Tag:", style="Sidebar.TLabel").pack(
            anchor=tk.W, pady=(10, 0)
        )
        self.tag_var = tk.StringVar()
        self.tag_combo = ttk.Combobox(search_frame, textvariable=self.tag_var, state="readonly")
        self.tag_combo.pack(fill=tk.X, pady=(5, 0))
        self.tag_combo.bind("<<ComboboxSelected>>", self.on_tag_filter)

        clear_btn = ttk.Button(
            search_frame, text="Clear Filters", command=self.clear_filters, style="Sidebar.TButton"
        )
        clear_btn.pack(fill=tk.X, pady=(10, 0))

        tree_frame = ttk.Frame(self.sidebar, style="Sidebar.TFrame")
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=(10, 15))

        self.tree = ttk.Treeview(tree_frame, columns=("type",), show="tree", selectmode="browse")
        self.tree.column("#0", width=200, minwidth=150)
        self.tree.column("type", width=70, minwidth=70)
        self.tree.heading("type", text="Type")

        self.tree_scroll = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.tree_scroll.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)
        self.tree.bind("<Double-1>", self.on_tree_double_click)

        btn_frame = ttk.Frame(self.sidebar, style="Sidebar.TFrame")
        btn_frame.pack(fill=tk.X, pady=(0, 15), padx=15)

        self.add_category_btn = ttk.Button(
            btn_frame, text="Add Category", command=self.add_category, style="Sidebar.TButton"
        )
        self.add_category_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        self.add_command_btn = ttk.Button(
            btn_frame, text="Add Command", command=self.add_command, style="Sidebar.TButton"
        )
        self.add_command_btn.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(5, 0))

        self.delete_btn = ttk.Button(
            btn_frame, text="Delete", command=self.delete_item, style="Sidebar.TButton"
        )
        self.delete_btn.pack(fill=tk.X, pady=(5, 0))

        self.notebook = ttk.Notebook(self.main_area)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.detail_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.detail_frame, text="Details")

        ttk.Label(self.detail_frame, text="Name:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(
            self.detail_frame, textvariable=self.name_var, width=60, font=("Segoe UI", 10)
        )
        self.name_entry.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)

        ttk.Label(self.detail_frame, text="Tags (comma-separated):").grid(
            row=1, column=0, sticky=tk.W, padx=5, pady=5
        )
        self.tags_var = tk.StringVar()
        self.tags_entry = ttk.Entry(
            self.detail_frame, textvariable=self.tags_var, width=60, font=("Segoe UI", 10)
        )
        self.tags_entry.grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)

        ttk.Label(self.detail_frame, text="Description:").grid(
            row=2, column=0, sticky=tk.NW, padx=5, pady=5
        )
        self.desc_text = scrolledtext.ScrolledText(
            self.detail_frame, height=6, width=70, font=("Segoe UI", 10)
        )
        self.desc_text.grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)

        ttk.Label(self.detail_frame, text="Command:").grid(
            row=3, column=0, sticky=tk.NW, padx=5, pady=5
        )
        self.cmd_text = scrolledtext.ScrolledText(
            self.detail_frame, height=8, width=70, font=("Courier New", 10)
        )
        self.cmd_text.grid(row=3, column=1, sticky=tk.W, padx=5, pady=5)

        self.save_btn = ttk.Button(
            self.detail_frame, text="Save Changes", command=self.save_changes, style="Accent.TButton"
        )
        self.save_btn.grid(row=4, column=1, sticky=tk.W, padx=5, pady=5)

        self.preview_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.preview_frame, text="Preview")

        self.preview_text = scrolledtext.ScrolledText(
            self.preview_frame, height=30, width=80, font=("Segoe UI", 10)
        )
        self.preview_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.preview_text.config(state=tk.DISABLED)

        self.command_list_frame = ttk.Frame(self.notebook)

        self.command_canvas = tk.Canvas(self.command_list_frame, bg="white", highlightthickness=0)
        self.command_scrollbar = ttk.Scrollbar(
            self.command_list_frame, orient="vertical", command=self.command_canvas.yview
        )
        self.command_scrollable_frame = ttk.Frame(self.command_canvas)

        self.command_scrollable_frame.bind(
            "<Configure>",
            lambda e: self.command_canvas.configure(scrollregion=self.command_canvas.bbox("all")),
        )

        self.command_canvas.create_window((0, 0), window=self.command_scrollable_frame, anchor="nw")
        self.command_canvas.configure(yscrollcommand=self.command_scrollbar.set)

        self.command_canvas.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        self.command_scrollbar.pack(side="right", fill="y")

        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = ttk.Label(self.main_area, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

        self.menu_bar = tk.Menu(root, bg=self.bg_color, fg="black")
        self.root.config(menu=self.menu_bar)

        self.file_menu = tk.Menu(self.menu_bar, tearoff=0, bg=self.bg_color, fg="black")
        self.menu_bar.add_cascade(label="File", menu=self.file_menu)
        self.file_menu.add_command(label="New", command=self.new_file)
        self.file_menu.add_command(label="Open", command=self.open_file)
        self.file_menu.add_command(label="Save", command=self.save_file)
        self.file_menu.add_command(label="Import from Text", command=self.import_from_text)
        self.file_menu.add_separator()
        self.file_menu.add_command(label="Exit", command=self.root.quit)

        self.tools_menu = tk.Menu(self.menu_bar, tearoff=0, bg=self.bg_color, fg="black")
        self.menu_bar.add_cascade(label="Tools", menu=self.tools_menu)
        self.tools_menu.add_command(label="Generate Cheat Sheet", command=self.generate_cheat_sheet)

        self.root_node = self.tree.insert("", "end", text="Root", values=("Category",), open=True)
        self.current_tree_node = self.root_node
        self.node_map = {self.root_node: self.organizer.root}

        self.selected_node = None

        self.load_sample_data()

        # Always show Command List tab and populate it
        self.notebook.add(self.command_list_frame, text="Command List")
        self.update_command_list()
        self.notebook.select(self.command_list_frame)

        self.on_mode_change()

    def on_mode_change(self, event=None):
        self.mode = self.mode_var.get()

        # Ensure the Command List tab exists in both modes and refresh it
        if not any(self.notebook.tab(t, "text") == "Command List" for t in self.notebook.tabs()):
            self.notebook.add(self.command_list_frame, text="Command List")

        self.update_command_list()

        if self.mode == "Edit":
            self.status_var.set("Edit mode: You can modify the command structure")
        else:
            self.status_var.set("Copy mode: Click on commands to copy them to clipboard")

    def update_command_list(self):
        for widget in self.command_scrollable_frame.winfo_children():
            widget.destroy()

        # Always show all commands regardless of selection
        commands = self.organizer.get_all_commands()

        for i, command in enumerate(commands):
            frame = ttk.Frame(self.command_scrollable_frame)
            frame.pack(fill=tk.X, padx=5, pady=5)

            text_frame = ttk.Frame(frame)
            text_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

            name_label = ttk.Label(text_frame, text=command.name, font=("Segoe UI", 11, "bold"))
            name_label.pack(anchor=tk.W)

            if command.description:
                desc_label = ttk.Label(text_frame, text=command.description, font=("Segoe UI", 9))
                desc_label.pack(anchor=tk.W)

            # Note: ttk.Label does not support background directly; kept for parity with original
            cmd_label = ttk.Label(
                text_frame,
                text=command.command,
                font=("Courier New", 10),
            )
            cmd_label.pack(anchor=tk.W, fill=tk.X, pady=(5, 0))

            copy_btn = ttk.Button(
                frame, text="Copy", style="Copy.TButton", command=lambda cmd=command.command: self.copy_to_clipboard(cmd)
            )
            copy_btn.pack(side=tk.RIGHT, padx=5)

            if i < len(commands) - 1:
                ttk.Separator(self.command_scrollable_frame, orient="horizontal").pack(
                    fill=tk.X, padx=5, pady=5
                )

    def load_sample_data(self):
        tools = [
            {
                "name": "Nikto",
                "is_category": True,
                "children": [
                    {
                        "name": "Scan Tuning",
                        "is_category": True,
                        "children": [
                            {
                                "name": "File Upload",
                                "description": "Test for file upload capabilities",
                                "command": "nikto -Tuning 1",
                                "tags": ["scan", "upload"],
                            },
                            {
                                "name": "Interesting Files",
                                "description": "Check for interesting files",
                                "command": "nikto -Tuning 2",
                                "tags": ["scan", "files"],
                            },
                        ],
                    },
                    {
                        "name": "Output Options",
                        "is_category": True,
                        "children": [
                            {
                                "name": "Verbose Output",
                                "description": "Enable verbose output",
                                "command": "nikto -v",
                                "tags": ["output", "verbose"],
                            },
                            {
                                "name": "Format Output",
                                "description": "Format output as CSV",
                                "command": "nikto -Format csv",
                                "tags": ["output", "csv"],
                            },
                        ],
                    },
                ],
            },
            {
                "name": "Nmap",
                "is_category": True,
                "children": [
                    {
                        "name": "Scan Techniques",
                        "is_category": True,
                        "children": [
                            {
                                "name": "TCP SYN Scan",
                                "description": "Stealth SYN scan",
                                "command": "nmap -sS",
                                "tags": ["scan", "tcp", "stealth"],
                            },
                            {
                                "name": "Version Detection",
                                "description": "Detect service versions",
                                "command": "nmap -sV",
                                "tags": ["scan", "version"],
                            },
                            {
                                "name": "Null Scan",
                                "description": "Null scan technique",
                                "command": "nmap -sN",
                                "tags": ["scan", "stealth"],
                            },
                            {
                                "name": "FIN Scan",
                                "description": "FIN scan technique",
                                "command": "nmap -sF",
                                "tags": ["scan", "stealth"],
                            },
                            {
                                "name": "Xmas Scan",
                                "description": "Xmas scan technique",
                                "command": "nmap -sX",
                                "tags": ["scan", "stealth"],
                            },
                        ],
                    },
                    {
                        "name": "Host Discovery",
                        "is_category": True,
                        "children": [
                            {
                                "name": "Skip Host Discovery",
                                "description": "Assume all hosts are online",
                                "command": "nmap -Pn",
                                "tags": ["discovery", "skip"],
                            },
                            {
                                "name": "TCP SYN Discovery",
                                "description": "Discover hosts using TCP SYN",
                                "command": "nmap -PS",
                                "tags": ["discovery", "tcp"],
                            },
                            {
                                "name": "UDP Discovery",
                                "description": "Discover hosts using UDP",
                                "command": "nmap -PU",
                                "tags": ["discovery", "udp"],
                            },
                        ],
                    },
                    {
                        "name": "Output Options",
                        "is_category": True,
                        "children": [
                            {
                                "name": "Normal Output",
                                "description": "Normal output format",
                                "command": "nmap -oN",
                                "tags": ["output", "normal"],
                            },
                            {
                                "name": "XML Output",
                                "description": "Output in XML format",
                                "command": "nmap -oX",
                                "tags": ["output", "xml"],
                            },
                        ],
                    },
                ],
            },
        ]

        for tool in tools:
            self.add_sample_data(tool, self.root_node)

        self.update_tag_combo()
        self.update_command_list()

    def add_sample_data(self, data, parent_tree_id):
        node = CommandNode(
            data["name"],
            data.get("description", ""),
            data.get("command", ""),
            data.get("is_category", False),
            data.get("tags", []),
        )

        if parent_tree_id in getattr(self, "node_map", {}):
            parent_node = self.node_map[parent_tree_id]
            parent_node.add_child(node)

        tree_id = self.tree.insert(
            parent_tree_id,
            "end",
            text=data["name"],
            values=(("Category" if data.get("is_category", False) else "Command"),),
        )
        self.node_map[tree_id] = node

        for tag in data.get("tags", []):
            self.organizer.all_tags.add(tag)

        for child_data in data.get("children", []):
            self.add_sample_data(child_data, tree_id)

    def add_category(self):
        name = simpledialog.askstring("Add Category", "Enter category name:")
        if name:
            new_node = self.organizer.add_node(name, is_category=True)
            parent_id = self.tree.focus() or self.root_node
            new_tree_node = self.tree.insert(parent_id, "end", text=name, values=("Category",))
            self.node_map[new_tree_node] = new_node
            self.tree.item(parent_id, open=True)
            self.status_var.set(f"Added category: {name}")
            self.update_command_list()

    def add_command(self):
        parent_id = self.tree.focus() or self.root_node
        parent_node = self.node_map.get(parent_id)

        if not parent_node or not parent_node.is_category:
            self.status_var.set("Please select a category to add a command to")
            return

        name = simpledialog.askstring("Add Command", "Enter command name:")
        if name:
            new_node = self.organizer.add_node(name, is_category=False)
            new_tree_node = self.tree.insert(parent_id, "end", text=name, values=("Command",))
            self.node_map[new_tree_node] = new_node
            self.tree.item(parent_id, open=True)
            self.status_var.set(f"Added command: {name}")
            self.update_command_list()

    def delete_item(self):
        selected_item = self.tree.focus()
        if not selected_item or selected_item == self.root_node:
            self.status_var.set("Cannot delete root node")
            return

        node = self.node_map.get(selected_item)
        if node:
            confirm = messagebox.askyesno(
                "Confirm Delete", f"Are you sure you want to delete '{node.name}'?"
            )
            if confirm:
                self.organizer.delete_node(node)
                self.tree.delete(selected_item)
                del self.node_map[selected_item]
                self.status_var.set(f"Deleted: {node.name}")
                self.update_command_list()

    def on_tree_select(self, event):
        selected_item = self.tree.focus()
        if selected_item:
            self.selected_node = self.node_map.get(selected_item)
            if self.selected_node:
                self.name_var.set(self.selected_node.name)
                self.tags_var.set(", ".join(self.selected_node.tags))
                self.desc_text.delete(1.0, tk.END)
                self.desc_text.insert(1.0, self.selected_node.description)
                self.cmd_text.delete(1.0, tk.END)
                self.cmd_text.insert(1.0, self.selected_node.command)

                self.update_preview()
                # Keep command list up to date
                self.update_command_list()

    def on_tree_double_click(self, event):
        item = self.tree.identify("item", event.x, event.y)
        if item:
            node = self.node_map.get(item)
            if node and not node.is_category:
                self.copy_to_clipboard(node.command)

    def copy_to_clipboard(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status_var.set("Command copied to clipboard")

    def save_changes(self):
        if self.selected_node:
            self.selected_node.name = self.name_var.get()
            self.selected_node.tags = [
                tag.strip() for tag in self.tags_var.get().split(",") if tag.strip()
            ]
            self.selected_node.description = self.desc_text.get(1.0, tk.END).strip()
            self.selected_node.command = self.cmd_text.get(1.0, tk.END).strip()

            for tag in self.selected_node.tags:
                self.organizer.all_tags.add(tag)
            self.update_tag_combo()

            selected_item = self.tree.focus()
            if selected_item:
                self.tree.item(selected_item, text=self.selected_node.name)

            self.update_preview()
            self.update_command_list()

            self.status_var.set("Changes saved successfully")

    def update_preview(self):
        self.preview_text.config(state=tk.NORMAL)
        self.preview_text.delete(1.0, tk.END)

        if self.selected_node:
            preview_content = f"Name: {self.selected_node.name}\n\n"
            preview_content += f"Tags: {', '.join(self.selected_node.tags)}\n\n"
            preview_content += f"Description:\n{self.selected_node.description}\n\n"
            preview_content += f"Command:\n{self.selected_node.command}"

            self.preview_text.insert(1.0, preview_content)

        self.preview_text.config(state=tk.DISABLED)

    def new_file(self):
        if messagebox.askyesno(
            "New File", "Create a new file? Any unsaved changes will be lost."
        ):
            self.organizer = CommandOrganizer()
            self.tree.delete(*self.tree.get_children())
            self.root_node = self.tree.insert("", "end", text="Root", values=("Category",), open=True)
            self.node_map = {self.root_node: self.organizer.root}
            self.current_tree_node = self.root_node
            self.selected_node = None
            self.name_var.set("")
            self.tags_var.set("")
            self.desc_text.delete(1.0, tk.END)
            self.cmd_text.delete(1.0, tk.END)
            self.update_tag_combo()
            self.update_command_list()
            self.status_var.set("New file created")

    def open_file(self):
        filename = filedialog.askopenfilename(filetypes=[("JSON files", "*.json")])
        if filename:
            try:
                self.organizer.import_from_json(filename)
                self.tree.delete(*self.tree.get_children())
                self.node_map = {}
                self.root_node = self.build_tree(self.organizer.root, "")
                self.current_tree_node = self.root_node
                self.selected_node = None
                self.name_var.set("")
                self.tags_var.set("")
                self.desc_text.delete(1.0, tk.END)
                self.cmd_text.delete(1.0, tk.END)
                self.update_tag_combo()
                self.update_command_list()
                self.status_var.set(f"Opened file: {os.path.basename(filename)}")
            except Exception as e:
                self.status_var.set(f"Failed to open file: {str(e)}")

    def build_tree(self, node, parent):
        item_id = self.tree.insert(
            parent, "end", text=node.name, values=(("Category" if node.is_category else "Command"),)
        )
        self.node_map[item_id] = node

        for child in node.children:
            self.build_tree(child, item_id)

        return item_id

    def save_file(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".json", filetypes=[("JSON files", "*.json")]
        )
        if filename:
            try:
                self.organizer.export_to_json(filename)
                self.status_var.set(f"File saved: {os.path.basename(filename)}")
            except Exception as e:
                self.status_var.set(f"Failed to save file: {str(e)}")

    def import_from_text(self):
        self.status_var.set("Import from text feature would be implemented here")

    def generate_cheat_sheet(self):
        cheat_sheet = self.generate_cheat_sheet_text(self.organizer.root, 0)

        cheat_window = tk.Toplevel(self.root)
        cheat_window.title("Command Cheat Sheet")
        cheat_window.geometry("800x600")

        text_area = scrolledtext.ScrolledText(cheat_window, wrap=tk.WORD, font=("Segoe UI", 10))
        text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        text_area.insert(1.0, cheat_sheet)
        text_area.config(state=tk.DISABLED)

    def generate_cheat_sheet_text(self, node, level):
        indent = "  " * level
        text = ""

        if level > 0:
            text += f"{indent}{node.name}\n"
            if not node.is_category and node.command:
                text += f"{indent}  Command: {node.command}\n"
            if node.description:
                text += f"{indent}  Description: {node.description}\n"
            if node.tags:
                text += f"{indent}  Tags: {', '.join(node.tags)}\n"
            text += "\n"

        for child in node.children:
            text += self.generate_cheat_sheet_text(child, level + 1)

        return text

    def on_search(self, event):
        query = self.search_var.get().lower()
        if not query:
            for item in self.tree.get_children():
                self.tree.item(item, tags=())
            return

        for item in self.tree.get_children():
            self.tree.item(item, tags=())

        search_root = None
        if self.context_search_var.get():
            selected_item = self.tree.focus()
            if selected_item:
                search_root = self.node_map.get(selected_item)

        results = self.organizer.search_nodes(query, search_root)

        for result in results:
            for item, node in self.node_map.items():
                if node == result:
                    self.tree.item(item, tags=("found",))
                    parent = self.tree.parent(item)
                    while parent:
                        self.tree.item(parent, open=True)
                        parent = self.tree.parent(parent)

        self.tree.tag_configure("found", background="yellow")

    def on_tag_filter(self, event):
        tag = self.tag_var.get()
        if not tag:
            return

        for item in self.tree.get_children():
            self.tree.item(item, tags=())

        results = self.organizer.find_nodes_by_tag(tag)

        for result in results:
            for item, node in self.node_map.items():
                if node == result:
                    self.tree.item(item, tags=("found",))
                    parent = self.tree.parent(item)
                    while parent:
                        self.tree.item(parent, open=True)
                        parent = self.tree.parent(parent)

    def clear_filters(self):
        self.search_var.set("")
        self.tag_var.set("")
        for item in self.tree.get_children():
            self.tree.item(item, tags=())
        self.status_var.set("Filters cleared")

    def update_tag_combo(self):
        self.tag_combo["values"] = sorted(self.organizer.all_tags)


if __name__ == "__main__":
    root = tk.Tk()
    app = ModernCommandOrganizerApp(root)
    root.mainloop()

