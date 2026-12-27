"""Home Safety desktop parent console. Local Wi-Fi control for up to five Android devices."""
import hashlib, json, os, tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import discovery, protocol

CONFIG_DIR = os.path.join(os.path.dirname(__file__), "configs")
MAX_CHILDREN = 5
ADMIN_PIN_FILE = os.path.join(CONFIG_DIR, "_admin_pin.json")
os.makedirs(CONFIG_DIR, exist_ok=True)


def hash_pin(pin): return hashlib.sha256(pin.encode("utf-8")).hexdigest()
def child_config_path(slot): return os.path.join(CONFIG_DIR, f"child_{slot}.json")
def load_child_config(slot):
    path = child_config_path(slot)
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f: data = json.load(f)
        except Exception: data = {}
    else: data = {}
    defaults = {"name": f"Child {slot}", "ip": "", "pairing_key": "", "app_rules": {},
                "time_limits": {}, "allowed_domains": [], "browsing_filter_enabled": True,
                "uninstall_protection": False, "hide_icon": False}
    defaults.update(data)
    return defaults

def save_child_config(slot, config):
    with open(child_config_path(slot), "w", encoding="utf-8") as f: json.dump(config, f, indent=2)

class ParentApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Home Safety  |  Parent Console")
        self.geometry("1120x850")
        self.minsize(980, 720)
        self.configure(bg="#eef2f7")
        self._style()
        if not self.login(): self.destroy(); return
        self.configs = [load_child_config(i) for i in range(1, MAX_CHILDREN + 1)]
        self.tabs = []
        header = tk.Frame(self, bg="#102a43", height=82); header.pack(fill="x")
        tk.Label(header, text="⌂  HOME SAFETY", bg="#102a43", fg="white", font=("Segoe UI", 19, "bold")).pack(anchor="w", padx=24, pady=(14,0))
        tk.Label(header, text="Family device management  •  Local Wi-Fi control", bg="#102a43", fg="#b8c9d9", font=("Segoe UI", 9)).pack(anchor="w", padx=58)
        body = ttk.Frame(self, padding=14); body.pack(fill="both", expand=True)
        self.notebook = ttk.Notebook(body); self.notebook.pack(fill="both", expand=True)
        for i, cfg in enumerate(self.configs, 1):
            tab = ChildTab(self.notebook, i, cfg)
            self.notebook.add(tab, text=f"  {cfg['name']}  ")
            self.tabs.append(tab)
        self.footer = ttk.Label(body, text="Ready  •  Pair devices on the same Wi-Fi network", style="Muted.TLabel")
        self.footer.pack(anchor="w", pady=(8,0))

    def _style(self):
        st = ttk.Style(self); st.theme_use("clam")
        st.configure("TFrame", background="#eef2f7")
        st.configure("TLabel", background="#eef2f7", foreground="#243b53", font=("Segoe UI", 10))
        st.configure("Muted.TLabel", foreground="#627d98", font=("Segoe UI", 9))
        st.configure("Title.TLabel", font=("Segoe UI", 13, "bold"), foreground="#102a43")
        st.configure("TButton", font=("Segoe UI", 9, "bold"), padding=(12,7), background="#d9e6f2", foreground="#102a43")
        st.map("TButton", background=[("active", "#bcccdc")])
        st.configure("Accent.TButton", background="#147d64", foreground="white")
        st.map("Accent.TButton", background=[("active", "#0e6655")])
        st.configure("Danger.TButton", background="#fce8e6", foreground="#a61b1b")
        st.configure("TNotebook", background="#eef2f7", borderwidth=0)
        st.configure("TNotebook.Tab", padding=(18,10), font=("Segoe UI", 9, "bold"))
        st.configure("TLabelframe", background="#ffffff", bordercolor="#d9e2ec")
        st.configure("TLabelframe.Label", background="#ffffff", foreground="#147d64", font=("Segoe UI", 10, "bold"))
        st.configure("Treeview", rowheight=27, font=("Segoe UI", 9), background="white", fieldbackground="white")
        st.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def login(self):
        if not os.path.exists(ADMIN_PIN_FILE):
            pin = simpledialog.askstring("Create Admin PIN", "Set a PIN for the parent console:", show="*")
            if not pin: return False
            with open(ADMIN_PIN_FILE, "w") as f: json.dump({"pin_hash": hash_pin(pin)}, f)
            return True
        with open(ADMIN_PIN_FILE) as f: stored = json.load(f)
        for _ in range(3):
            pin = simpledialog.askstring("Parent authentication", "Enter Admin PIN:", show="*")
            if pin is None: return False
            if hash_pin(pin) == stored["pin_hash"]: return True
        messagebox.showerror("Access denied", "Incorrect PIN."); return False

class ChildTab(ttk.Frame):
    def __init__(self, parent, slot, config):
        super().__init__(parent, padding=16); self.slot=slot; self.config=config; self.app_rows={}
        self._build()

    def card(self, parent, title):
        f=ttk.LabelFrame(parent, text=f"  {title}  ", padding=12); return f

    def _build(self):
        self.columnconfigure(0, weight=1); self.columnconfigure(1, weight=1)
        top=self.card(self,"DEVICE CONNECTION"); top.grid(row=0,column=0,columnspan=2,sticky="ew",pady=(0,12)); top.columnconfigure(1,weight=1)
        self.name=tk.StringVar(value=self.config['name']); self.ip=tk.StringVar(value=self.config['ip']); self.key=tk.StringVar(value=self.config['pairing_key'])
        self.password=tk.StringVar()
        ttk.Label(top,text="Child profile").grid(row=0,column=0,sticky="w",padx=5,pady=5); ttk.Entry(top,textvariable=self.name,width=22).grid(row=0,column=1,sticky="w",padx=5)
        ttk.Label(top,text="Phone IP address").grid(row=1,column=0,sticky="w",padx=5,pady=5); ttk.Entry(top,textvariable=self.ip,width=26).grid(row=1,column=1,sticky="w",padx=5)
        ttk.Button(top,text="⌕  Scan Wi-Fi",command=self.scan).grid(row=1,column=2,padx=5)
        ttk.Label(top,text="Pairing key").grid(row=2,column=0,sticky="w",padx=5,pady=5); ttk.Entry(top,textvariable=self.key,width=26).grid(row=2,column=1,sticky="w",padx=5)
        ttk.Button(top,text="Pair / Reconnect",style="Accent.TButton",command=self.pair).grid(row=2,column=2,padx=5)
        ttk.Button(top,text="Reset pairing key",style="Danger.TButton",command=self.reset_pair).grid(row=2,column=3,padx=5)
        ttk.Label(top,text="Parent password on child phone").grid(row=3,column=0,sticky="w",padx=5,pady=5); ttk.Entry(top,textvariable=self.password,show="•",width=26).grid(row=3,column=1,sticky="w",padx=5)
        ttk.Button(top,text="Check status",command=self.status).grid(row=3,column=2,padx=5)

        apps=self.card(self,"INSTALLED APPS  •  DOUBLE-CLICK TO ALLOW / BLOCK"); apps.grid(row=1,column=0,sticky="nsew",padx=(0,7),pady=5)
        apps.columnconfigure(0,weight=1); apps.rowconfigure(0,weight=1)
        self.app_tree=ttk.Treeview(apps,columns=("package","policy"),show="headings",height=11)
        self.app_tree.heading("package",text="App / Package"); self.app_tree.heading("policy",text="Policy")
        self.app_tree.column("package",width=320); self.app_tree.column("policy",width=85,anchor="center")
        self.app_tree.grid(row=0,column=0,sticky="nsew"); self.app_tree.bind("<Double-1>",self.toggle_app)
        ttk.Button(apps,text="↻  Load phone apps",command=self.load_apps).grid(row=1,column=0,sticky="w",pady=(8,0))

        web=self.card(self,"WEBSITE ALLOW-LIST  •  DEFAULT BLOCK"); web.grid(row=1,column=1,sticky="nsew",padx=(7,0),pady=5); web.columnconfigure(0,weight=1); web.rowconfigure(1,weight=1)
        ttk.Label(web,text="Add a domain (example.com or sub.example.com)",style="Muted.TLabel").grid(row=0,column=0,sticky="w")
        addrow=ttk.Frame(web); addrow.grid(row=1,column=0,sticky="nsew",pady=5); addrow.columnconfigure(0,weight=1)
        self.domain_entry=tk.StringVar(); ttk.Entry(addrow,textvariable=self.domain_entry).grid(row=0,column=0,sticky="ew")
        ttk.Button(addrow,text="＋ Add",command=self.add_domain).grid(row=0,column=1,padx=(5,0))
        self.domain_list=tk.Listbox(web,height=10,selectmode="extended",font=("Segoe UI",10),bd=0,highlightthickness=1,highlightbackground="#d9e2ec")
        self.domain_list.grid(row=2,column=0,sticky="nsew")
        ttk.Button(web,text="Remove selected domain(s)",command=self.remove_domains).grid(row=3,column=0,sticky="w",pady=(7,0))
        for d in self.config.get('allowed_domains',[]): self.domain_list.insert("end",d)

        bottom=self.card(self,"PROTECTION & DAILY LIMITS"); bottom.grid(row=2,column=0,columnspan=2,sticky="ew",pady=12); bottom.columnconfigure(1,weight=1)
        self.filter=tk.BooleanVar(value=self.config.get('browsing_filter_enabled',False)); self.uninstall=tk.BooleanVar(value=self.config.get('uninstall_protection',False)); self.hide=tk.BooleanVar(value=self.config.get('hide_icon',False))
        ttk.Checkbutton(bottom,text="Enable website filtering (block all except allowed domains)",variable=self.filter).grid(row=0,column=0,sticky="w",padx=5,pady=4)
        ttk.Checkbutton(bottom,text="Uninstall protection (Device Owner required)",variable=self.uninstall).grid(row=1,column=0,sticky="w",padx=5,pady=4)
        ttk.Checkbutton(bottom,text="Hide launcher icon (Device Owner required)",variable=self.hide).grid(row=2,column=0,sticky="w",padx=5,pady=4)
        ttk.Label(bottom,text="Daily limits: one package.name=minutes per line",style="Muted.TLabel").grid(row=0,column=1,sticky="w",padx=10)
        self.limits=tk.Text(bottom,height=4,width=42,font=("Consolas",9),bd=1,relief="solid"); self.limits.grid(row=1,column=1,rowspan=2,sticky="ew",padx=10)
        self.limits.insert("1.0","\n".join(f"{p}={m}" for p,m in self.config.get('time_limits',{}).items()))
        actions=ttk.Frame(self); actions.grid(row=3,column=0,columnspan=2,sticky="ew")
        ttk.Button(actions,text="Save & Push Rules",style="Accent.TButton",command=self.save_push).pack(side="left")
        self.status_label=ttk.Label(actions,text="Not connected",style="Muted.TLabel"); self.status_label.pack(side="left",padx=14)

    def parent_id(self): return f"parent-slot-{self.slot}"
    def scan(self):
        self.status_label.config(text="Scanning local Wi-Fi…"); self.update_idletasks()
        try: found=discovery.discover_child_devices()
        except Exception as e: messagebox.showerror("Scan failed",str(e)); return
        if not found: messagebox.showinfo("Scan", "No Home Safety phone found. Ensure both devices use the same Wi-Fi."); return
        choices=list(found.items()); self.ip.set(choices[0][1]['ip']); self.status_label.config(text=f"Found {len(choices)} device(s)")
        if len(choices)>1: messagebox.showinfo("Devices found","\n".join(f"{n}  →  {v['ip']}" for n,v in choices))

    def pair(self):
        try:
            r=protocol.pair(self.ip.get().strip(),self.key.get().strip(),self.parent_id())
            if r.get('ok'):
                self.status_label.config(text="Connected • pairing key retained"); messagebox.showinfo("Connected","Phone paired / reconnected successfully.")
            else: messagebox.showerror("Pairing failed",r.get('error','Unknown error'))
        except Exception as e: messagebox.showerror("Connection error",str(e))

    def reset_pair(self):
        if not messagebox.askyesno("Reset pairing?","This disconnects the current parent and creates a new random key on the phone. Continue?"): return
        try:
            r=protocol.reset_pairing(self.ip.get().strip(),self.key.get().strip(),self.parent_id())
            if r.get('ok'):
                self.key.set(r['pairing_key']); self.config['pairing_key']=r['pairing_key']; self.config['ip']=self.ip.get().strip(); save_child_config(self.slot,self.config)
                self.status_label.config(text="New pairing key generated"); messagebox.showinfo("Key reset","New key saved in this PC profile. Use it for the next pairing.")
            else: messagebox.showerror("Reset failed",r.get('error','Unknown error'))
        except Exception as e: messagebox.showerror("Reset failed",str(e))

    def load_apps(self):
        try:
            r=protocol.get_apps(self.ip.get().strip(),self.key.get().strip())
            if not r.get('ok'): raise RuntimeError(r.get('error','Unable to load apps'))
            self.app_tree.delete(*self.app_tree.get_children()); self.app_rows={}
            for a in r.get('apps',[]):
                iid=self.app_tree.insert('', 'end', values=(f"{a['label']}  ·  {a['package']}","ALLOW" if a.get('allowed',True) else "BLOCK"))
                self.app_rows[iid]=a['package']
            self.status_label.config(text=f"Loaded {len(r.get('apps',[]))} installed apps")
        except Exception as e: messagebox.showerror("App list unavailable",str(e))

    def toggle_app(self,event=None):
        sel=self.app_tree.selection()
        for iid in sel:
            vals=list(self.app_tree.item(iid,'values')); vals[1]="BLOCK" if vals[1]=="ALLOW" else "ALLOW"; self.app_tree.item(iid,values=vals)

    def add_domain(self):
        raw=self.domain_entry.get().strip().lower()
        raw=raw.removeprefix('https://').removeprefix('http://').split('/')[0].split(':')[0].removeprefix('www.').strip('.')
        if not raw or '.' not in raw or any(c.isspace() for c in raw): messagebox.showwarning("Invalid domain","Enter a domain such as example.com"); return
        existing=set(self.domain_list.get(0,'end'))
        if raw not in existing: self.domain_list.insert('end',raw)
        self.domain_entry.set("")

    def remove_domains(self):
        for i in reversed(self.domain_list.curselection()): self.domain_list.delete(i)

    def save_push(self):
        rules={}
        for iid,pkg in self.app_rows.items(): rules[pkg]=self.app_tree.item(iid,'values')[1]=='ALLOW'
        # Preserve previously configured rules not present in current visible app inventory.
        merged=dict(self.config.get('app_rules',{})); merged.update(rules)
        limits={}
        for line in self.limits.get('1.0','end').splitlines():
            if '=' in line:
                p,v=line.split('=',1)
                try: limits[p.strip()]=max(0,int(v.strip()))
                except ValueError: pass
        self.config.update(name=self.name.get().strip() or f"Child {self.slot}",ip=self.ip.get().strip(),pairing_key=self.key.get().strip(),app_rules=merged,time_limits=limits,
                           allowed_domains=list(self.domain_list.get(0,'end')),browsing_filter_enabled=self.filter.get(),uninstall_protection=self.uninstall.get(),hide_icon=self.hide.get())
        save_child_config(self.slot,self.config)
        try:
            r=protocol.push_config(self.config['ip'],self.config['pairing_key'],merged,limits,self.config['allowed_domains'],self.password.get(),self.filter.get())
            if not r.get('ok'): raise RuntimeError(r.get('error','Push failed'))
            p=protocol.set_protection(self.config['ip'],self.config['pairing_key'],self.uninstall.get(),self.hide.get())
            self.status_label.config(text="Rules pushed successfully" if p.get('ok') else f"Rules pushed • protection: {p.get('error')}")
        except Exception as e: self.status_label.config(text=f"Saved locally • push failed: {e}")

    def status(self):
        try:
            r=protocol.get_status(self.ip.get().strip(),self.key.get().strip())
            self.status_label.config(text=f"{'Connected' if r.get('ok') else 'Error'}  •  {r}")
        except Exception as e: self.status_label.config(text=f"Phone unreachable: {e}")

if __name__=='__main__':
    app=ParentApp(); app.mainloop()
