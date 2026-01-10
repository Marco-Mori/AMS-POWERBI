"""
Interfaccia grafica per la gestione degli accessi Power BI
Permette di gestire utenti/gruppi su workspace, app e report con selezione multipla
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import List, Dict, Optional
import threading
from powerbi_client import PowerBIClient
from auth import PowerBIAuth
from graph_client import GraphClient
import pandas as pd
from datetime import datetime


class PowerBIManagerGUI:
    """Interfaccia grafica per la gestione del tenant Power BI"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Power BI Access Manager")
        self.root.geometry("1400x800")

        # Client Power BI
        try:
            self.client = PowerBIClient()
            # Client Graph (opzionale, non blocca l'avvio se fallisce)
            try:
                self.graph_client = GraphClient(self.client.auth)
            except Exception as e:
                print(f"Graph Client Init Warning: {e}")
                self.graph_client = None
                
        except Exception as e:
            messagebox.showerror("Errore Autenticazione",
                                f"Impossibile autenticarsi: {e}\n\n"
                                "Verifica le credenziali nel file .env")
            self.root.destroy()
            return

        # Dati caricati
        self.workspaces: List[Dict] = []
        self.reports: List[Dict] = []
        self.apps: List[Dict] = []
        self.apps: List[Dict] = []
        self.current_users: List[Dict] = []
        # Dizionario per tracciare utenti unici trovati: {email: {dettagli}}
        self.known_users: Dict[str, Dict] = {}

        # Setup UI
        self.setup_ui()

    def _sort_treeview_column(self, tree: ttk.Treeview, col: str, reverse: bool):
        """Ordina la colonna della treeview cliccata"""
        l = [(tree.set(k, col), k) for k in tree.get_children('')]
        
        # Tenta ordinamento numerico se possibile, altrimenti stringa
        try:
            l.sort(key=lambda t: int(t[0]), reverse=reverse)
        except ValueError:
            l.sort(key=lambda t: t[0].lower(), reverse=reverse)

        # Riordina items
        for index, (val, k) in enumerate(l):
            tree.move(k, '', index)

        # Aggiorna intestazione per prossimo click (inverti ordine)
        tree.heading(col, command=lambda: self._sort_treeview_column(tree, col, not reverse))

    def _setup_treeview_sorting(self, tree: ttk.Treeview):
        """Configura l'ordinamento al click sulle colonne"""
        for col in tree["columns"]:
            tree.heading(col, command=lambda c=col: self._sort_treeview_column(tree, c, False))

    def setup_ui(self):
        """Configura l'interfaccia utente"""

        # Notebook per tab
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 1: Gestione Workspace
        self.workspace_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.workspace_tab, text="Workspace")
        self.setup_workspace_tab()

        # Tab 2: Gestione App
        self.app_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.app_tab, text="App")
        self.setup_app_tab()

        # Tab 3: Gestione Report
        self.report_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.report_tab, text="Report")
        self.setup_report_tab()

        # Tab 4: Gestione Utenti
        self.user_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.user_tab, text="Utenti")
        self.setup_user_tab()

        # Tab 5: Gruppi AD
        self.group_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.group_tab, text="Gruppi AD")
        self.setup_groups_tab()

        # Tab 6: Export & Batch Operations
        self.export_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.export_tab, text="Export & Batch")
        self.setup_export_tab()

        # Status bar
        self.status_var = tk.StringVar(value="Pronto")
        status_bar = ttk.Label(self.root, textvariable=self.status_var,
                              relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def setup_workspace_tab(self):
        """Configura il tab di gestione workspace"""

        # Frame principale con due colonne
        main_frame = ttk.Frame(self.workspace_tab)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Colonna sinistra: Lista workspace
        left_frame = ttk.LabelFrame(main_frame, text="Workspace", padding=10)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        # Pulsante carica workspace
        # Pulsante carica workspace
        ttk.Button(left_frame, text="Carica Workspace",
                  command=self.load_workspaces).pack(fill=tk.X, pady=(0, 5))
        
        # Pulsanti gestione
        manage_frame = ttk.Frame(left_frame)
        manage_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Button(manage_frame, text="Crea Nuovo",
                  command=self.create_workspace_dialog).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 2))
        ttk.Button(manage_frame, text="Modifica",
                  command=self.update_workspace_dialog).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(2, 2))
        ttk.Button(manage_frame, text="Elimina",
                  command=self.delete_selected_workspace).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(2, 0))

        # Search box
        search_frame = ttk.Frame(left_frame)
        search_frame.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(search_frame, text="Cerca:").pack(side=tk.LEFT)
        self.ws_search_var = tk.StringVar()
        self.ws_search_var.trace('w', self.filter_workspaces)
        ttk.Entry(search_frame, textvariable=self.ws_search_var).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        # Checkbox per workspace personali
        filter_frame = ttk.Frame(left_frame)
        filter_frame.pack(fill=tk.X, pady=(0, 5))
        self.show_personal_ws_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(filter_frame, text="Mostra workspace personali (My Workspace)",
                       variable=self.show_personal_ws_var,
                       command=self.filter_workspaces).pack(anchor=tk.W)

        # Treeview workspace con checkbox
        ws_frame = ttk.Frame(left_frame)
        ws_frame.pack(fill=tk.BOTH, expand=True)

        ws_scroll = ttk.Scrollbar(ws_frame)
        ws_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.ws_tree = ttk.Treeview(ws_frame, columns=("ID", "Nome", "Tipo"),
                                    show="tree headings", yscrollcommand=ws_scroll.set)
        self.ws_tree.heading("#0", text="✓")
        self.ws_tree.heading("ID", text="ID")
        self.ws_tree.heading("Nome", text="Nome")
        self.ws_tree.heading("Tipo", text="Tipo")
        self.ws_tree.column("#0", width=30)
        self.ws_tree.column("ID", width=100)
        self.ws_tree.column("Nome", width=250)
        self.ws_tree.column("Tipo", width=100)
        self.ws_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        ws_scroll.config(command=self.ws_tree.yview)
        
        self._setup_treeview_sorting(self.ws_tree)

        # Bind per selezione workspace
        self.ws_tree.bind('<<TreeviewSelect>>', self.on_workspace_select)

        # Colonna destra: Gestione utenti
        right_frame = ttk.LabelFrame(main_frame, text="Utenti Workspace", padding=10)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        # Info workspace selezionato
        self.ws_info_var = tk.StringVar(value="Nessun workspace selezionato")
        ttk.Label(right_frame, textvariable=self.ws_info_var,
                 font=('', 10, 'bold')).pack(fill=tk.X, pady=(0, 10))

        # Frame azioni
        action_frame = ttk.Frame(right_frame)
        action_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(action_frame, text="Aggiungi Utenti",
                  command=self.add_users_to_workspace).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(action_frame, text="Rimuovi Selezionati",
                  command=self.remove_users_from_workspace).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(action_frame, text="Aggiorna Lista",
                  command=self.refresh_workspace_users).pack(side=tk.LEFT)

        # Treeview utenti
        users_frame = ttk.Frame(right_frame)
        users_frame.pack(fill=tk.BOTH, expand=True)

        users_scroll = ttk.Scrollbar(users_frame)
        users_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.ws_users_tree = ttk.Treeview(users_frame,
                                          columns=("Email", "Ruolo", "Tipo"),
                                          show="tree headings",
                                          yscrollcommand=users_scroll.set,
                                          selectmode="extended")
        self.ws_users_tree.heading("#0", text="✓")
        self.ws_users_tree.heading("Email", text="Email/Nome")
        self.ws_users_tree.heading("Ruolo", text="Ruolo")
        self.ws_users_tree.heading("Tipo", text="Tipo")
        self.ws_users_tree.column("#0", width=30)
        self.ws_users_tree.column("Email", width=250)
        self.ws_users_tree.column("Ruolo", width=100)
        self.ws_users_tree.column("Tipo", width=100)
        self.ws_users_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        users_scroll.config(command=self.ws_users_tree.yview)
        
        self._setup_treeview_sorting(self.ws_users_tree)

        # Configura griglia
        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(0, weight=1)

    def setup_app_tab(self):
        """Configura il tab di gestione app"""

        main_frame = ttk.Frame(self.app_tab)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Lista app
        left_frame = ttk.LabelFrame(main_frame, text="App", padding=10)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        ttk.Button(left_frame, text="Carica App",
                  command=self.load_apps).pack(fill=tk.X, pady=(0, 10))

        # Search
        search_frame = ttk.Frame(left_frame)
        search_frame.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(search_frame, text="Cerca:").pack(side=tk.LEFT)
        self.app_search_var = tk.StringVar()
        self.app_search_var.trace('w', self.filter_apps)
        ttk.Entry(search_frame, textvariable=self.app_search_var).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        # Treeview app
        app_frame = ttk.Frame(left_frame)
        app_frame.pack(fill=tk.BOTH, expand=True)

        app_scroll = ttk.Scrollbar(app_frame)
        app_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.app_tree = ttk.Treeview(app_frame, columns=("ID", "Nome"),
                                     show="tree headings", yscrollcommand=app_scroll.set)
        self.app_tree.heading("#0", text="✓")
        self.app_tree.heading("ID", text="ID")
        self.app_tree.heading("Nome", text="Nome")
        self.app_tree.column("#0", width=30)
        self.app_tree.column("ID", width=150)
        self.app_tree.column("Nome", width=300)
        self.app_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        app_scroll.config(command=self.app_tree.yview)
        
        self._setup_treeview_sorting(self.app_tree)

        self.app_tree.bind('<<TreeviewSelect>>', self.on_app_select)

        # Utenti app
        right_frame = ttk.LabelFrame(main_frame, text="Utenti App", padding=10)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        self.app_info_var = tk.StringVar(value="Nessuna app selezionata")
        ttk.Label(right_frame, textvariable=self.app_info_var,
                 font=('', 10, 'bold')).pack(fill=tk.X, pady=(0, 10))

        # Treeview utenti app
        app_users_frame = ttk.Frame(right_frame)
        app_users_frame.pack(fill=tk.BOTH, expand=True)

        app_users_scroll = ttk.Scrollbar(app_users_frame)
        app_users_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.app_users_tree = ttk.Treeview(app_users_frame,
                                           columns=("Email", "Permesso"),
                                           show="headings",
                                           yscrollcommand=app_users_scroll.set)
        self.app_users_tree.heading("Email", text="Email/Nome")
        self.app_users_tree.heading("Permesso", text="Permesso")
        self.app_users_tree.column("Email", width=300)
        self.app_users_tree.column("Permesso", width=150)
        self.app_users_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        app_users_scroll.config(command=self.app_users_tree.yview)
        
        self._setup_treeview_sorting(self.app_users_tree)

        main_frame.columnconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(0, weight=1)

    def setup_report_tab(self):
        """Configura il tab di gestione report"""

        main_frame = ttk.Frame(self.report_tab)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Button(main_frame, text="Carica Report",
                  command=self.load_reports).pack(fill=tk.X, pady=(0, 10))

        # Search
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill=tk.X, pady=(0, 5))
        ttk.Label(search_frame, text="Cerca:").pack(side=tk.LEFT)
        self.report_search_var = tk.StringVar()
        self.report_search_var.trace('w', self.filter_reports)
        ttk.Entry(search_frame, textvariable=self.report_search_var).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

        # Treeview report
        report_frame = ttk.Frame(main_frame)
        report_frame.pack(fill=tk.BOTH, expand=True)

        report_scroll = ttk.Scrollbar(report_frame)
        report_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.report_tree = ttk.Treeview(report_frame,
                                        columns=("ID", "Nome", "Workspace"),
                                        show="tree headings",
                                        yscrollcommand=report_scroll.set)
        self.report_tree.heading("#0", text="✓")
        self.report_tree.heading("ID", text="ID")
        self.report_tree.heading("Nome", text="Nome")
        self.report_tree.heading("Workspace", text="Workspace")
        self.report_tree.column("#0", width=30)
        self.report_tree.column("ID", width=150)
        self.report_tree.column("Nome", width=350)
        self.report_tree.column("Workspace", width=200)
        self.report_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        report_scroll.config(command=self.report_tree.yview)
        
        self._setup_treeview_sorting(self.report_tree)

    def setup_export_tab(self):
        """Configura il tab per export e operazioni batch"""

        main_frame = ttk.Frame(self.export_tab)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Export section
        export_frame = ttk.LabelFrame(main_frame, text="Esportazione Dati", padding=10)
        export_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(export_frame,
                 text="Esporta le liste complete in formato Excel o CSV").pack(anchor=tk.W)

        btn_frame = ttk.Frame(export_frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(btn_frame, text="Esporta Workspace",
                  command=lambda: self.export_data('workspaces')).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="Esporta App",
                  command=lambda: self.export_data('apps')).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="Esporta Report",
                  command=lambda: self.export_data('reports')).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="Esporta Tutto",
                  command=self.export_all_data).pack(side=tk.LEFT)

        # Batch operations section
        batch_frame = ttk.LabelFrame(main_frame, text="Operazioni Batch", padding=10)
        batch_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(batch_frame,
                 text="Applica modifiche multiple ai workspace selezionati").pack(anchor=tk.W)

        # Batch add users
        add_frame = ttk.Frame(batch_frame)
        add_frame.pack(fill=tk.X, pady=(10, 5))

        ttk.Label(add_frame, text="Email/Gruppo:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.batch_email_var = tk.StringVar()
        ttk.Entry(add_frame, textvariable=self.batch_email_var, width=40).grid(
            row=0, column=1, padx=(5, 10), sticky=tk.W)

        ttk.Label(add_frame, text="Ruolo:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.batch_role_var = tk.StringVar(value="Viewer")
        role_combo = ttk.Combobox(add_frame, textvariable=self.batch_role_var,
                                  values=["Admin", "Member", "Contributor", "Viewer"],
                                  state="readonly", width=15)
        role_combo.grid(row=1, column=1, padx=(5, 10), sticky=tk.W)

        ttk.Label(add_frame, text="Tipo:").grid(row=2, column=0, sticky=tk.W, pady=2)
        self.batch_type_var = tk.StringVar(value="User")
        type_combo = ttk.Combobox(add_frame, textvariable=self.batch_type_var,
                                  values=["User", "Group", "App"],
                                  state="readonly", width=15)
        type_combo.grid(row=2, column=1, padx=(5, 10), sticky=tk.W)

        ttk.Button(add_frame, text="Aggiungi ai Workspace Selezionati",
                  command=self.batch_add_user).grid(row=3, column=0, columnspan=2,
                                                    pady=(10, 0), sticky=tk.W)

        # Log area
        log_frame = ttk.LabelFrame(batch_frame, text="Log Operazioni", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        log_scroll = ttk.Scrollbar(log_frame)
        log_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.log_text = tk.Text(log_frame, height=15, yscrollcommand=log_scroll.set)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_scroll.config(command=self.log_text.yview)

    # ==================== WORKSPACE METHODS ====================

    def load_workspaces(self):
        """Carica tutti i workspace del tenant"""
        self.set_status("Caricamento workspace in corso...")

        def task():
            try:
                self.workspaces = self.client.get_all_workspaces()
                self.root.after(0, self.populate_workspace_tree)
                self.root.after(0, lambda: self.set_status(
                    f"Caricati {len(self.workspaces)} workspace"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror(
                    "Errore", f"Errore nel caricamento workspace: {e}"))
                self.root.after(0, lambda: self.set_status("Errore"))

        threading.Thread(target=task, daemon=True).start()

    def populate_workspace_tree(self):
        """Popola la treeview con i workspace"""
        self.ws_tree.delete(*self.ws_tree.get_children())

        search_term = self.ws_search_var.get().lower()
        show_personal = self.show_personal_ws_var.get()

        for ws in self.workspaces:
            name = ws.get('name', 'N/A')
            ws_type = ws.get('type', 'Workspace')

            # Filtra workspace personali se il checkbox non è selezionato
            if not show_personal and ws_type == 'PersonalGroup':
                continue

            # Filtra per testo di ricerca
            if search_term and search_term not in name.lower():
                continue

            self.ws_tree.insert('', tk.END, values=(
                ws.get('id', 'N/A'),
                name,
                ws_type
            ))

    def filter_workspaces(self, *args):
        """Filtra i workspace in base alla ricerca"""
        self.populate_workspace_tree()

    def on_workspace_select(self, event):
        """Gestisce la selezione di un workspace"""
        selection = self.ws_tree.selection()
        if not selection:
            return

        item = self.ws_tree.item(selection[0])
        ws_id = item['values'][0]
        ws_name = item['values'][1]

        self.ws_info_var.set(f"Workspace: {ws_name}")
        self.current_workspace_id = ws_id

        # Carica utenti del workspace
        self.refresh_workspace_users()

    def refresh_workspace_users(self):
        """Aggiorna la lista utenti del workspace selezionato"""
        if not hasattr(self, 'current_workspace_id'):
            return

        self.set_status("Caricamento utenti...")

        def task():
            try:
                users = self.client.get_workspace_users(self.current_workspace_id)
                self.current_users = users
                # Aggiorna registro utenti noti
                for u in users:
                    email = u.get('emailAddress') or u.get('userPrincipalName')
                    if email:
                        self.known_users[email] = u
                self.root.after(0, self.refresh_users_list) # Aggiorna tab utenti se aperto
                self.root.after(0, self.populate_workspace_users)
                self.root.after(0, lambda: self.set_status(
                    f"Caricati {len(users)} utenti"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror(
                    "Errore", f"Errore nel caricamento utenti: {e}"))
                self.root.after(0, lambda: self.set_status("Errore"))

        threading.Thread(target=task, daemon=True).start()

    def populate_workspace_users(self):
        """Popola la treeview con gli utenti del workspace"""
        self.ws_users_tree.delete(*self.ws_users_tree.get_children())

        for user in self.current_users:
            self.ws_users_tree.insert('', tk.END, values=(
                user.get('emailAddress') or user.get('displayName', 'N/A'),
                user.get('groupUserAccessRight', 'N/A'),
                user.get('principalType', 'N/A')
            ))

    def add_users_to_workspace(self):
        """Apre dialog per aggiungere utenti al workspace"""
        if not hasattr(self, 'current_workspace_id'):
            messagebox.showwarning("Attenzione", "Seleziona prima un workspace")
            return

        # Dialog per input
        dialog = tk.Toplevel(self.root)
        dialog.title("Aggiungi Utenti")
        dialog.geometry("400x250")

        ttk.Label(dialog, text="Email o Nome Gruppo:").pack(pady=(10, 0))
        email_entry = ttk.Entry(dialog, width=50)
        email_entry.pack(pady=5)

        ttk.Label(dialog, text="Ruolo:").pack(pady=(10, 0))
        role_var = tk.StringVar(value="Viewer")
        ttk.Combobox(dialog, textvariable=role_var,
                    values=["Admin", "Member", "Contributor", "Viewer"],
                    state="readonly").pack(pady=5)

        ttk.Label(dialog, text="Tipo:").pack(pady=(10, 0))
        type_var = tk.StringVar(value="User")
        ttk.Combobox(dialog, textvariable=type_var,
                    values=["User", "Group", "App"],
                    state="readonly").pack(pady=5)

        def add():
            email = email_entry.get().strip()
            if not email:
                messagebox.showwarning("Attenzione", "Inserisci un'email o nome gruppo")
                return

            self.set_status("Aggiunta utente in corso...")

            def task():
                try:
                    self.client.add_user_to_workspace(
                        self.current_workspace_id,
                        email,
                        role_var.get(),
                        type_var.get()
                    )
                    self.root.after(0, lambda: messagebox.showinfo(
                        "Successo", f"Utente {email} aggiunto con successo"))
                    self.root.after(0, self.refresh_workspace_users)
                    self.root.after(0, dialog.destroy)
                    self.root.after(0, lambda: self.set_status("Pronto"))
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Errore", f"Errore nell'aggiunta utente: {e}"))
                    self.root.after(0, lambda: self.set_status("Errore"))

            threading.Thread(target=task, daemon=True).start()

        ttk.Button(dialog, text="Aggiungi", command=add).pack(pady=20)

    def remove_users_from_workspace(self):
        """Rimuove gli utenti selezionati dal workspace"""
        if not hasattr(self, 'current_workspace_id'):
            messagebox.showwarning("Attenzione", "Seleziona prima un workspace")
            return

        selection = self.ws_users_tree.selection()
        if not selection:
            messagebox.showwarning("Attenzione", "Seleziona almeno un utente da rimuovere")
            return

        emails = [self.ws_users_tree.item(item)['values'][0] for item in selection]

        if not messagebox.askyesno("Conferma",
                                   f"Rimuovere {len(emails)} utente/i dal workspace?"):
            return

        self.set_status("Rimozione utenti in corso...")

        def task():
            try:
                results = self.client.batch_remove_users_from_workspace(
                    self.current_workspace_id, emails)

                success = sum(1 for r in results if r['status'] == 'success')

                self.root.after(0, lambda: messagebox.showinfo(
                    "Completato", f"Rimossi {success}/{len(emails)} utenti"))
                self.root.after(0, self.refresh_workspace_users)
                self.root.after(0, lambda: self.set_status("Pronto"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror(
                    "Errore", f"Errore nella rimozione: {e}"))
                self.root.after(0, lambda: self.set_status("Errore"))

        threading.Thread(target=task, daemon=True).start()

    def create_workspace_dialog(self):
        """Apre dialog per creare un nuovo workspace"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Crea Nuovo Workspace")
        dialog.geometry("400x150")
        dialog.resizable(False, False)

        ttk.Label(dialog, text="Nome del Workspace:").pack(pady=(20, 0))
        name_entry = ttk.Entry(dialog, width=50)
        name_entry.pack(pady=10)
        name_entry.focus()

        def create():
            name = name_entry.get().strip()
            if not name:
                messagebox.showwarning("Attenzione", "Inserisci un nome per il workspace", parent=dialog)
                return

            self.set_status("Creazione workspace in corso...")
            dialog.destroy()

            def task():
                try:
                    result = self.client.create_workspace(name)
                    self.root.after(0, lambda: messagebox.showinfo(
                        "Successo", f"Workspace '{name}' creato con successo!\nID: {result.get('id', 'N/A')}"))
                    self.root.after(0, self.load_workspaces)  # Ricarica la lista
                    self.root.after(0, lambda: self.set_status("Pronto"))
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Errore", f"Errore nella creazione del workspace: {e}"))
                    self.root.after(0, lambda: self.set_status("Errore"))

            threading.Thread(target=task, daemon=True).start()

        # Bind Enter key
        name_entry.bind('<Return>', lambda e: create())

        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="Crea", command=create).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Annulla", command=dialog.destroy).pack(side=tk.LEFT, padx=5)

    def update_workspace_dialog(self):
        """Apre dialog per modificare/rinominare un workspace"""
        selection = self.ws_tree.selection()
        if not selection:
            messagebox.showwarning("Attenzione", "Seleziona un workspace da modificare")
            return

        item = self.ws_tree.item(selection[0])
        ws_id = item['values'][0]
        ws_name = item['values'][1]

        dialog = tk.Toplevel(self.root)
        dialog.title(f"Modifica Workspace: {ws_name}")
        dialog.geometry("450x200")
        dialog.resizable(False, False)

        ttk.Label(dialog, text="Nuovo Nome:").pack(pady=(20, 0))
        name_entry = ttk.Entry(dialog, width=50)
        name_entry.insert(0, ws_name)
        name_entry.pack(pady=10)
        name_entry.focus()
        name_entry.select_range(0, tk.END)

        ttk.Label(dialog, text="Descrizione (opzionale):").pack(pady=(10, 0))
        desc_entry = ttk.Entry(dialog, width=50)
        desc_entry.pack(pady=10)

        def update():
            new_name = name_entry.get().strip()
            new_desc = desc_entry.get().strip()

            if not new_name:
                messagebox.showwarning("Attenzione", "Inserisci un nome valido", parent=dialog)
                return

            if new_name == ws_name and not new_desc:
                messagebox.showinfo("Info", "Nessuna modifica da applicare", parent=dialog)
                dialog.destroy()
                return

            self.set_status("Aggiornamento workspace in corso...")
            dialog.destroy()

            def task():
                try:
                    self.client.update_workspace(ws_id, new_name, new_desc if new_desc else None)
                    self.root.after(0, lambda: messagebox.showinfo(
                        "Successo", f"Workspace aggiornato con successo!\n\n"
                                   f"Nome: {new_name}" + (f"\nDescrizione: {new_desc}" if new_desc else "")))
                    self.root.after(0, self.load_workspaces)  # Ricarica la lista
                    self.root.after(0, lambda: self.set_status("Pronto"))
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Errore", f"Errore nell'aggiornamento del workspace: {e}"))
                    self.root.after(0, lambda: self.set_status("Errore"))

            threading.Thread(target=task, daemon=True).start()

        # Bind Enter key
        name_entry.bind('<Return>', lambda e: update())
        desc_entry.bind('<Return>', lambda e: update())

        btn_frame = ttk.Frame(dialog)
        btn_frame.pack(pady=15)
        ttk.Button(btn_frame, text="Aggiorna", command=update).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Annulla", command=dialog.destroy).pack(side=tk.LEFT, padx=5)

    def delete_selected_workspace(self):
        """Elimina il workspace selezionato"""
        selection = self.ws_tree.selection()
        if not selection:
            messagebox.showwarning("Attenzione", "Seleziona un workspace da eliminare")
            return

        item = self.ws_tree.item(selection[0])
        ws_id = item['values'][0]
        ws_name = item['values'][1]

        if not messagebox.askyesno("Conferma Eliminazione",
                                   f"Sei sicuro di voler eliminare il workspace '{ws_name}'?\n\n"
                                   f"ATTENZIONE: Questa operazione eliminerà tutti i report, "
                                   f"dashboard e dataset contenuti nel workspace.\n\n"
                                   f"Questa azione è IRREVERSIBILE!",
                                   icon='warning'):
            return

        self.set_status("Eliminazione workspace in corso...")

        def task():
            try:
                self.client.delete_workspace(ws_id)
                self.root.after(0, lambda: messagebox.showinfo(
                    "Successo", f"Workspace '{ws_name}' eliminato con successo"))
                self.root.after(0, self.load_workspaces)  # Ricarica la lista
                self.root.after(0, lambda: self.set_status("Pronto"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror(
                    "Errore", f"Errore nell'eliminazione del workspace: {e}"))
                self.root.after(0, lambda: self.set_status("Errore"))

        threading.Thread(target=task, daemon=True).start()

    # ==================== APP METHODS ====================

    def load_apps(self):
        """Carica tutte le app del tenant"""
        self.set_status("Caricamento app in corso...")

        def task():
            try:
                self.apps = self.client.get_all_apps(top=500)
                self.root.after(0, self.populate_app_tree)
                self.root.after(0, lambda: self.set_status(
                    f"Caricate {len(self.apps)} app"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror(
                    "Errore", f"Errore nel caricamento app: {e}"))
                self.root.after(0, lambda: self.set_status("Errore"))

        threading.Thread(target=task, daemon=True).start()

    def populate_app_tree(self):
        """Popola la treeview con le app"""
        self.app_tree.delete(*self.app_tree.get_children())

        search_term = self.app_search_var.get().lower()

        for app in self.apps:
            name = app.get('name', 'N/A')
            if search_term and search_term not in name.lower():
                continue

            self.app_tree.insert('', tk.END, values=(
                app.get('id', 'N/A'),
                name
            ))

    def filter_apps(self, *args):
        """Filtra le app in base alla ricerca"""
        self.populate_app_tree()

    def on_app_select(self, event):
        """Gestisce la selezione di un'app"""
        selection = self.app_tree.selection()
        if not selection:
            return

        item = self.app_tree.item(selection[0])
        app_id = item['values'][0]
        app_name = item['values'][1]

        self.app_info_var.set(f"App: {app_name}")

        # Carica utenti dell'app
        self.set_status("Caricamento utenti app...")

        def task():
            try:
                users = self.client.get_app_users(app_id)
                # Aggiorna registro utenti noti
                for u in users:
                    email = u.get('emailAddress') or u.get('userPrincipalName')
                    if email:
                        self.known_users[email] = u
                self.root.after(0, self.refresh_users_list)
                self.root.after(0, lambda: self.populate_app_users(users))
                self.root.after(0, lambda: self.set_status(
                    f"Caricati {len(users)} utenti"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror(
                    "Errore", f"Errore nel caricamento utenti app: {e}"))
                self.root.after(0, lambda: self.set_status("Errore"))

        threading.Thread(target=task, daemon=True).start()

    def populate_app_users(self, users):
        """Popola la treeview con gli utenti dell'app"""
        self.app_users_tree.delete(*self.app_users_tree.get_children())

        for user in users:
            self.app_users_tree.insert('', tk.END, values=(
                user.get('emailAddress') or user.get('displayName', 'N/A'),
                user.get('appUserAccessRight', 'N/A')
            ))

    # ==================== REPORT METHODS ====================

    def load_reports(self):
        """Carica tutti i report del tenant"""
        self.set_status("Caricamento report in corso...")

        def task():
            try:
                # Se mancano i workspace, caricali prima per poter risolvere i nomi
                if not self.workspaces:
                    self.root.after(0, lambda: self.set_status("Caricamento workspace preliminare..."))
                    self.workspaces = self.client.get_all_workspaces()
                    # Aggiorna anche la tab workspace già che ci siamo
                    self.root.after(0, self.populate_workspace_tree)

                self.root.after(0, lambda: self.set_status("Caricamento report..."))
                self.reports = self.client.get_all_reports()
                self.root.after(0, self.populate_report_tree)
                self.root.after(0, lambda: self.set_status(
                    f"Caricati {len(self.reports)} report"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror(
                    "Errore", f"Errore nel caricamento report: {e}"))
                self.root.after(0, lambda: self.set_status("Errore"))

        threading.Thread(target=task, daemon=True).start()

    def populate_report_tree(self):
        """Popola la treeview con i report"""
        self.report_tree.delete(*self.report_tree.get_children())

        search_term = self.report_search_var.get().lower()

        for report in self.reports:
            name = report.get('name', 'N/A')
            if search_term and search_term not in name.lower():
                continue

            # Trova il nome del workspace
            ws_name = 'N/A'
            ws_id = report.get('workspaceId')
            if ws_id and self.workspaces:
                ws = next((w for w in self.workspaces if w.get('id') == ws_id), None)
                if ws:
                    ws_name = ws.get('name', 'N/A')

            self.report_tree.insert('', tk.END, values=(
                report.get('id', 'N/A'),
                name,
                ws_name
            ))

    def filter_reports(self, *args):
        """Filtra i report in base alla ricerca"""
        self.populate_report_tree()

    # ==================== GROUP AD METHODS ====================

    def setup_groups_tab(self):
        """Configura il tab Gruppi AD"""
        main_frame = ttk.Frame(self.group_tab)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Paned Window verticale
        paned = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)
        
        # Sinistra: Lista Gruppi
        left_frame = ttk.LabelFrame(paned, text="Gruppi Azure AD", padding=5)
        paned.add(left_frame, weight=1)
        
        ttk.Button(left_frame, text="Carica Gruppi", command=self.load_graph_groups).pack(fill=tk.X, pady=(0, 5))
        
        self.groups_tree = ttk.Treeview(left_frame, 
                                       columns=("Nome", "ID"),
                                       show="headings")
        self.groups_tree.heading("Nome", text="Nome Gruppo")
        self.groups_tree.heading("ID", text="ID")
        self.groups_tree.column("Nome", width=200)
        
        self.groups_tree.pack(fill=tk.BOTH, expand=True)
        self.groups_tree.bind('<<TreeviewSelect>>', self.on_group_select)
        
        self._setup_treeview_sorting(self.groups_tree)
        
        # Destra: Lista Membri
        right_frame = ttk.LabelFrame(paned, text="Membri del Gruppo", padding=5)
        paned.add(right_frame, weight=2)
        
        self.members_tree = ttk.Treeview(right_frame,
                                        columns=("Nome", "Email", "Tipo"),
                                        show="headings")
        self.members_tree.heading("Nome", text="Display Name")
        self.members_tree.heading("Email", text="Email / UPN")
        self.members_tree.heading("Tipo", text="Tipo")
        
        self.members_tree.pack(fill=tk.BOTH, expand=True)
        self._setup_treeview_sorting(self.members_tree)

    def load_graph_groups(self):
        """Carica la lista dei gruppi da Graph API"""
        if not self.graph_client:
            messagebox.showwarning("Graph API", "Client Graph non inizializzato.")
            return

        def task():
            self.root.after(0, lambda: self.set_status("Caricamento gruppi AD..."))
            groups = self.graph_client.get_all_groups(top=500)
            
            self.root.after(0, lambda: self._populate_groups_tree(groups))
            self.root.after(0, lambda: self.set_status(f"Caricati {len(groups)} gruppi AD"))

        threading.Thread(target=task, daemon=True).start()

    def _populate_groups_tree(self, groups):
        self.groups_tree.delete(*self.groups_tree.get_children())
        for g in groups:
            self.groups_tree.insert('', tk.END, values=(
                g.get('displayName'),
                g.get('id')
            ))

    def on_group_select(self, event):
        """Carica i membri quando si seleziona un gruppo"""
        selection = self.groups_tree.selection()
        if not selection:
            return
            
        item = self.groups_tree.item(selection[0])
        group_id = item['values'][1]
        group_name = item['values'][0]
        
        def task():
            self.root.after(0, lambda: self.set_status(f"Caricamento membri di {group_name}..."))
            members = self.graph_client.get_group_members(group_id)
            
            self.root.after(0, lambda: self._populate_members_tree(members))
            self.root.after(0, lambda: self.set_status(f"Caricati {len(members)} membri per {group_name}"))
            
        threading.Thread(target=task, daemon=True).start()

    def _populate_members_tree(self, members):
        self.members_tree.delete(*self.members_tree.get_children())
        for m in members:
            # Tipo: User, Group, o altro
            m_type = m.get('@odata.type', '').split('.')[-1]
            self.members_tree.insert('', tk.END, values=(
                m.get('displayName'),
                m.get('userPrincipalName') or m.get('mail') or 'N/A',
                m_type
            ))

    
    def setup_user_tab(self):
        """Configura il tab di gestione utenti"""
        
        main_frame = ttk.Frame(self.user_tab)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Toolbar
        toolbar = ttk.Frame(main_frame)
        toolbar.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Label(toolbar, text="Email Utente:").pack(side=tk.LEFT, padx=(0, 5))
        self.user_input_var = tk.StringVar()
        entry = ttk.Entry(toolbar, textvariable=self.user_input_var, width=40)
        entry.pack(side=tk.LEFT, padx=(0, 5))
        entry.bind('<Return>', lambda e: self.add_manual_user())
        
        ttk.Button(toolbar, text="Ispeziona / Aggiungi Utente", 
                  command=self.add_manual_user).pack(side=tk.LEFT, padx=(0, 5))
                  
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10)
        
        ttk.Button(toolbar, text="Aggiorna Lista da Workspace/App caricati", 
                  command=self.refresh_users_list).pack(side=tk.LEFT)

        # Treeview Utenti Noti
        list_frame = ttk.LabelFrame(main_frame, text="Utenti Rilevati (dai workspace/app consultati)", padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True)
        
        scroll = ttk.Scrollbar(list_frame)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.user_tree = ttk.Treeview(list_frame, 
                                     columns=("Email", "Tipo"),
                                     show="headings", 
                                     yscrollcommand=scroll.set)
                                     
        self.user_tree.heading("Email", text="Email / UPN")
        self.user_tree.heading("Tipo", text="Tipo Principal")
        self.user_tree.column("Email", width=400)
        self.user_tree.column("Tipo", width=150)
        
        self.user_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.config(command=self.user_tree.yview)
        
        self._setup_treeview_sorting(self.user_tree)
        
        self.user_tree.bind('<Double-1>', self.on_user_double_click)

    def add_manual_user(self):
        """Aggiunge manualmente un utente alla lista e apre i dettagli"""
        email = self.user_input_var.get().strip()
        if not email:
            messagebox.showwarning("Attenzione", "Inserisci un'email valida")
            return
            
        # Aggiungi e apri
        self.known_users[email] = {'principalType': 'Unknown/Manual'}
        self.refresh_users_list()
        self.open_user_details(email)

    def refresh_users_list(self):
        """Aggiorna la lista utenti nella treeview"""
        self.user_tree.delete(*self.user_tree.get_children())
        
        for email in sorted(self.known_users.keys()):
            data = self.known_users[email]
            self.user_tree.insert('', tk.END, values=(
                email,
                data.get('principalType', 'N/A')
            ))

    def on_user_double_click(self, event):
        """Gestisce il doppio click su un utente"""
        selection = self.user_tree.selection()
        if not selection:
            return
            
        item = self.user_tree.item(selection[0])
        email = item['values'][0]
        self.open_user_details(email)

    def open_user_details(self, email: str):
        """Apre una finestra di dettaglio con gli accessi dell'utente"""
        window = tk.Toplevel(self.root)
        window.title(f"Dettagli Accesso: {email}")
        window.geometry("800x600")
        
        # Header
        ttk.Label(window, text=f"Analisi accessi per: {email}", 
                 font=('', 12, 'bold')).pack(pady=10)
                 
        status_lbl = ttk.Label(window, text="Caricamento in corso...")
        status_lbl.pack(pady=5)
        
        # Treeview risultati
        tree_frame = ttk.Frame(window)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scroll = ttk.Scrollbar(tree_frame)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        res_tree = ttk.Treeview(tree_frame, 
                               columns=("Tipo", "Nome", "Accesso", "ID"),
                               show="headings",
                               yscrollcommand=scroll.set)
        
        res_tree.heading("Tipo", text="Tipo Artefatto")
        res_tree.heading("Nome", text="Nome")
        res_tree.heading("Accesso", text="Permesso")
        res_tree.heading("ID", text="ID")
        
        res_tree.column("Tipo", width=100)
        res_tree.column("Nome", width=300)
        res_tree.column("Accesso", width=150)
        res_tree.column("ID", width=200)
        
        res_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.config(command=res_tree.yview)
        
        # Abilita sorting anche qui
        self._setup_treeview_sorting(res_tree)
        
        # Task di caricamento
        def load():
            try:
                # 1. Risoluzione ID Grafo locale
                user_graph_id = None
                
                if email in self.known_users:
                    user_data = self.known_users[email]
                    found_id = user_data.get('id') or user_data.get('identifier')
                    if found_id and '@' not in found_id:
                         user_graph_id = found_id
                
                # 2. Se non trovato localmente, usa Microsoft Graph API
                if not user_graph_id:
                    try:
                        window.after(0, lambda: status_lbl.config(text="Sto cercando l'ID su Azure AD..."))
                        user_graph_id = self.graph_client.get_user_id(email)
                        if not user_graph_id:
                            # Prova come gruppo
                            user_graph_id = self.graph_client.get_group_id(email)
                    except Exception as ge:
                        print(f"Errore Graph API: {ge}")

                # Fallback finale all'email (probabilmente fallirà)
                if not user_graph_id:
                    user_graph_id = email
                    window.after(0, lambda: status_lbl.config(
                         text="⚠️ ID non trovato su Azure. Uso email (potrebbe fallire).", foreground="red"))
                
                # Chiamata API per ottenere gli accessi
                result = self.client.get_user_artifact_access(user_graph_id)
                print(f"DEBUG: Keys nella risposta: {list(result.keys())}")
                
                # Prova diverse chiavi per robustezza
                entities = result.get('artifactAccessEntities')
                if entities is None:
                     entities = result.get('ArtifactAccessEntities')
                if entities is None:
                     entities = result.get('value', [])
                
                print(f"DEBUG: Trovate {len(entities)} entità accessibili")
                
                # Popola treeview
                window.after(0, lambda: self._populate_access_tree(res_tree, entities))
                title_text = f"Trovati {len(entities)} artefatti (ID: {user_graph_id})"
                window.after(0, lambda: status_lbl.config(text=title_text, foreground="black"))
                
            except Exception as e:
                window.after(0, lambda: messagebox.showerror(
                    "Errore", f"Impossibile recuperare accessi: {e}", parent=window))
                window.after(0, lambda: status_lbl.config(text="Errore nel caricamento", foreground="red"))

        threading.Thread(target=load, daemon=True).start()

    def _populate_access_tree(self, tree, entities):
        """Helper per popolare la treeview dettagli"""
        tree.delete(*tree.get_children())
        for entity in entities:
            tree.insert('', tk.END, values=(
                entity.get('artifactType', 'N/A'),
                entity.get('displayName', 'N/A'),
                entity.get('accessRight', 'N/A'),
                entity.get('artifactId', 'N/A')
            ))

    # ==================== EXPORT METHODS ====================

    def export_data(self, data_type: str):
        """Esporta i dati in formato Excel"""
        data_map = {
            'workspaces': (self.workspaces, "workspaces"),
            'apps': (self.apps, "apps"),
            'reports': (self.reports, "reports")
        }

        if data_type not in data_map:
            return

        data, name = data_map[data_type]

        if not data:
            messagebox.showwarning("Attenzione",
                                  f"Nessun dato da esportare. Carica prima i {name}.")
            return

        # Dialog per salvataggio
        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("CSV files", "*.csv")],
            initialfile=f"powerbi_{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )

        if not filename:
            return

        try:
            df = pd.DataFrame(data)

            if filename.endswith('.csv'):
                df.to_csv(filename, index=False, encoding='utf-8-sig')
            else:
                df.to_excel(filename, index=False, engine='openpyxl')

            messagebox.showinfo("Successo", f"Dati esportati in: {filename}")
            self.log(f"Esportati {len(data)} {name} in {filename}")
        except Exception as e:
            messagebox.showerror("Errore", f"Errore nell'esportazione: {e}")

    def export_all_data(self):
        """Esporta tutti i dati in un unico file Excel con sheet multipli"""
        if not any([self.workspaces, self.apps, self.reports]):
            messagebox.showwarning("Attenzione",
                                  "Nessun dato da esportare. Carica prima i dati.")
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=f"powerbi_complete_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )

        if not filename:
            return

        try:
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                if self.workspaces:
                    pd.DataFrame(self.workspaces).to_excel(
                        writer, sheet_name='Workspaces', index=False)
                if self.apps:
                    pd.DataFrame(self.apps).to_excel(
                        writer, sheet_name='Apps', index=False)
                if self.reports:
                    pd.DataFrame(self.reports).to_excel(
                        writer, sheet_name='Reports', index=False)

            messagebox.showinfo("Successo", f"Tutti i dati esportati in: {filename}")
            self.log(f"Esportazione completa in {filename}")
        except Exception as e:
            messagebox.showerror("Errore", f"Errore nell'esportazione: {e}")

    # ==================== BATCH OPERATIONS ====================

    def batch_add_user(self):
        """Aggiunge un utente a tutti i workspace selezionati"""
        email = self.batch_email_var.get().strip()
        role = self.batch_role_var.get()
        principal_type = self.batch_type_var.get()

        if not email:
            messagebox.showwarning("Attenzione", "Inserisci un'email o nome gruppo")
            return

        # Ottieni workspace selezionati
        selected = []
        for item in self.ws_tree.get_children():
            # In una versione completa, useresti checkbox per la selezione
            # Per ora usa la selezione corrente
            pass

        selection = self.ws_tree.selection()
        if not selection:
            messagebox.showwarning("Attenzione",
                                  "Seleziona almeno un workspace dalla lista")
            return

        ws_ids = [self.ws_tree.item(item)['values'][0] for item in selection]

        if not messagebox.askyesno("Conferma",
                                   f"Aggiungere {email} a {len(ws_ids)} workspace?"):
            return

        self.log(f"Inizio aggiunta batch: {email} a {len(ws_ids)} workspace")

        def task():
            success_count = 0
            for ws_id in ws_ids:
                try:
                    self.client.add_user_to_workspace(ws_id, email, role, principal_type)
                    success_count += 1
                    self.root.after(0, lambda w=ws_id: self.log(
                        f"✓ Aggiunto a workspace {w}"))
                except Exception as e:
                    self.root.after(0, lambda w=ws_id, err=e: self.log(
                        f"✗ Errore workspace {w}: {err}"))

            self.root.after(0, lambda: messagebox.showinfo(
                "Completato",
                f"Operazione completata: {success_count}/{len(ws_ids)} workspace"))
            self.root.after(0, lambda: self.set_status("Pronto"))

        threading.Thread(target=task, daemon=True).start()

    # ==================== UTILITY METHODS ====================

    def set_status(self, message: str):
        """Aggiorna la status bar"""
        self.status_var.set(message)

    def log(self, message: str):
        """Aggiunge un messaggio al log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)

    def run(self):
        """Avvia l'applicazione"""
        self.root.mainloop()


if __name__ == "__main__":
    app = PowerBIManagerGUI()
    app.run()
