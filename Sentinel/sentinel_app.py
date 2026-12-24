import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import threading

import app as sentinel


COLORS = {
    "sidebar": "#141a1d",
    "sidebar_text": "#9daaa9",
    "canvas": "#161c1f",
    "white": "#20282b",
    "ink": "#eaf0f2",
    "muted": "#9daaa9",
    "line": "#343d40",
    "green": "#b8dcd7",
    "green_light": "#9cc2be",
    "red": "#d85d4f",
    "amber": "#dda647",
}


class RoundedPanel(tk.Frame):
    def __init__(self, parent, surface, border, radius=18, **kwargs):
        super().__init__(parent, bg=parent.cget("bg"), bd=0, highlightthickness=0, **kwargs)
        self.surface = surface
        self.border = border
        self.radius = radius
        self.background = tk.Canvas(
            self, bg=parent.cget("bg"), highlightthickness=0, bd=0
        )
        self.background.place(x=0, y=0, relwidth=1, relheight=1)
        self.bind("<Configure>", self.draw_surface)

    def draw_surface(self, _event=None):
        width = max(self.winfo_width() - 1, 1)
        height = max(self.winfo_height() - 1, 1)
        radius = min(self.radius, width // 2, height // 2)
        points = [
            radius, 0, width - radius, 0,
            width, radius, width, height - radius,
            width - radius, height, radius, height,
            0, height - radius, 0, radius,
        ]
        self.background.delete("surface")
        self.background.create_polygon(
            points,
            smooth=True,
            splinesteps=16,
            fill=self.surface,
            outline=self.border,
            width=1,
            tags="surface",
        )


class SentinelApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SENTINEL — Customer Risk Intelligence")
        self.geometry("1280x820")
        self.minsize(1120, 720)
        self.configure(bg=COLORS["canvas"])
        self.attributes("-alpha", 0.96)

        try:
            self.iconbitmap(default="")
        except tk.TclError:
            pass

        self.data_source = Path(sentinel.DATA_PATH)
        self.current_view = None

        self.configure_styles()
        self.build_shell()
        self.show_overview()

    def configure_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("S.Treeview",
                        background=COLORS["white"],
                        fieldbackground=COLORS["white"],
                        foreground=COLORS["ink"],
                        borderwidth=0,
                        rowheight=44,
                        relief="flat",
                        font=("Segoe UI", 10))
        style.configure("S.Treeview.Heading",
                        background="#252e31",
                        foreground=COLORS["muted"],
                        borderwidth=0,
                        font=("Segoe UI", 9, "bold"),
                        relief="flat")
        style.map("S.Treeview",
                  background=[("selected", "#354b4a")],
                  foreground=[("selected", "#eaf0f2")])

    def build_shell(self):
        sidebar = tk.Frame(self, bg=COLORS["sidebar"], width=76)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=COLORS["sidebar"])
        brand.pack(fill="x", padx=18, pady=(22, 28))
        tk.Canvas(brand, width=40, height=40, bg=COLORS["sidebar"], highlightthickness=0).create_oval(
            3, 3, 37, 37, outline=COLORS["green_light"], width=2
        )
        brand_mark = tk.Frame(brand, width=40, height=40, bg=COLORS["sidebar"])
        brand_mark.place(x=0, y=0)
        tk.Canvas(brand_mark, width=40, height=40, bg=COLORS["sidebar"], highlightthickness=0).create_oval(
            15, 15, 25, 25, outline="#eaf0f2", width=2
        )

        self.nav_buttons = {}
        nav_items = [
            ("overview", "⌂", "Home"),
            ("customers", "◉", "Clients"),
            ("interventions", "✦", "Actions"),
            ("models", "◇", "Models"),
        ]
        for key, icon, label in nav_items:
            button = tk.Button(
                sidebar, text=f"{icon}\n{label}", anchor="center",
                bg=COLORS["sidebar"], fg=COLORS["sidebar_text"],
                activebackground="#354b4a", activeforeground=COLORS["green"],
                bd=0, relief="flat", cursor="hand2",
                font=("Segoe UI", 8), padx=1, pady=5,
                command=lambda view=key: self.switch_view(view),
            )
            button.pack(fill="x", padx=8, pady=3, ipady=3)
            self.nav_buttons[key] = button

        footer = tk.Frame(sidebar, bg=COLORS["sidebar"])
        footer.pack(side="bottom", fill="x", padx=18, pady=22)
        tk.Canvas(footer, width=40, height=32, bg=COLORS["sidebar"], highlightthickness=0).create_oval(
            16, 11, 24, 19, fill=COLORS["green_light"], outline=COLORS["green_light"]
        )
        tk.Label(footer, text="LIVE", fg=COLORS["muted"], bg=COLORS["sidebar"],
                 font=("Segoe UI", 7, "bold"), anchor="center").place(x=0, y=22, width=40)

        main = tk.Frame(self, bg=COLORS["canvas"])
        main.pack(side="left", fill="both", expand=True)

        topbar = tk.Frame(main, bg=COLORS["white"], height=94,
                          highlightthickness=1, highlightbackground=COLORS["line"])
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        tk.Label(topbar, text="S E N T I N E L   /   CUSTOMER RETENTION", fg=COLORS["muted"],
                 bg=COLORS["white"], font=("Segoe UI", 8, "bold")).place(x=30, y=18)
        self.title_label = tk.Label(topbar, text="Executive overview",
                                    fg=COLORS["ink"], bg=COLORS["white"],
                                    font=("Segoe UI", 20, "bold"))
        self.title_label.place(x=30, y=42)

        tk.Button(topbar, text="Import CSV", command=self.import_csv,
                  bg="#354b4a", fg=COLORS["green"], bd=0, relief="flat",
                  padx=14, pady=7, cursor="hand2",
                  font=("Segoe UI", 9, "bold")).place(relx=1.0, x=-38, y=28, anchor="ne")

        self.content = tk.Frame(main, bg=COLORS["canvas"])
        self.content.pack(fill="both", expand=True)

    def clear_content(self):
        for child in self.content.winfo_children():
            child.destroy()

    def set_nav(self, view):
        for key, button in self.nav_buttons.items():
            if key == view:
                button.configure(bg="#354b4a", fg=COLORS["green"])
            else:
                button.configure(bg=COLORS["sidebar"], fg=COLORS["sidebar_text"])

    def switch_view(self, view):
        self.set_nav(view)
        if view == "overview":
            self.show_overview()
        elif view == "customers":
            self.show_customers()
        elif view == "interventions":
            self.show_interventions()
        elif view == "models":
            self.show_models()

    def set_page_title(self, text):
        self.title_label.configure(text=text)

    def card(self, parent, x, y, width, height, label, value, detail=""):
        frame = RoundedPanel(parent, surface=COLORS["white"], border=COLORS["line"])
        frame.place(x=x, y=y, width=width, height=height)
        tk.Label(frame, text=label.upper(), fg=COLORS["muted"], bg=COLORS["white"],
                 font=("Segoe UI", 8, "bold")).place(x=18, y=16)
        tk.Label(frame, text=value, fg=COLORS["ink"], bg=COLORS["white"],
                 font=("Segoe UI", 23, "bold")).place(x=18, y=42)
        if detail:
            tk.Label(frame, text=detail, fg=COLORS["muted"], bg=COLORS["white"],
                     font=("Segoe UI", 9)).place(x=18, y=82)
        return frame

    def panel(self, parent, x, y, width, height, kicker, heading):
        frame = RoundedPanel(parent, surface=COLORS["white"], border=COLORS["line"])
        frame.place(x=x, y=y, width=width, height=height)
        tk.Label(frame, text=kicker.upper(), fg=COLORS["muted"], bg=COLORS["white"],
                 font=("Segoe UI", 8, "bold")).place(x=18, y=14)
        tk.Label(frame, text=heading, fg=COLORS["ink"], bg=COLORS["white"],
                 font=("Segoe UI", 14, "bold")).place(x=18, y=34)
        return frame

    def show_overview(self):
        self.current_view = "overview"
        self.set_page_title("Executive overview")
        self.set_nav("overview")
        self.clear_content()

        dashboard = sentinel.dashboard()
        kpis = dashboard["kpis"]
        body = tk.Frame(self.content, bg=COLORS["canvas"])
        body.pack(fill="both", expand=True, padx=38, pady=26)

        body.update_idletasks()
        available = body.winfo_width()
        gap = 14
        card_width = max(210, (available - gap * 3) // 4)

        self.card(body, 0, 0, card_width, 128, "Customers analyzed",
                  f"{kpis['totalCustomers']:,.0f}", "Portfolio in scope")
        self.card(body, card_width + gap, 0, card_width, 128, "High-risk customers",
                  f"{kpis['highRisk']:,.0f}",
                  f"{round(kpis['highRisk'] / kpis['totalCustomers'] * 100)}% of portfolio")
        self.card(body, (card_width + gap) * 2, 0, card_width, 128, "Monthly exposure",
                  f"${kpis['atRiskExposure']:,.0f}", "High and medium risk revenue")
        self.card(body, (card_width + gap) * 3, 0, card_width, 128, "Average risk",
                  f"{kpis['avgRisk']}%", "Live model estimate")

        left_width = int(card_width * 2 + gap)
        right_x = left_width + gap
        right_width = card_width * 2 - gap
        tenure = self.panel(body, 0, 142, left_width, 290, "Churn trend", "Churn rate by tenure")
        risk = self.panel(body, right_x, 142, right_width, 290, "Portfolio", "Risk distribution")
        priority = self.panel(body, 0, 446, left_width, 250, "Action queue", "Priority customers")
        signals = self.panel(body, right_x, 446, right_width, 250, "Model signals", "Leading risk factors")

        self.draw_tenure_chart(tenure, dashboard["churnByTenure"])
        self.draw_risk_distribution(risk, dashboard["riskDistribution"])
        self.draw_priority(priority)
        self.draw_signals(signals, dashboard["topSignals"])

    def draw_tenure_chart(self, panel, data):
        panel.update_idletasks()
        width = max(panel.winfo_width() - 36, 400)
        canvas = tk.Canvas(panel, bg=COLORS["white"], highlightthickness=0)
        canvas.place(x=18, y=74, width=width, height=190)
        height = 190
        canvas.configure(width=width, height=height)
        left, right, bottom, top = 34, width - 12, height - 34, 15
        max_rate = max(item["rate"] for item in data)
        slot = (right - left) / len(data)
        for index, item in enumerate(data):
            x1 = left + index * slot + slot * 0.2
            x2 = x1 + slot * 0.55
            bar_height = (item["rate"] / max_rate) * (bottom - top)
            y1 = bottom - bar_height
            canvas.create_rectangle(x1, y1, x2, bottom, fill=COLORS["green_light"], outline="")
            canvas.create_text((x1 + x2) / 2, y1 - 8, text=f"{item['rate']}%",
                               fill=COLORS["muted"], font=("Segoe UI", 8))
            canvas.create_text((x1 + x2) / 2, bottom + 12, text=item["period"],
                               fill=COLORS["muted"], font=("Segoe UI", 8))
        canvas.create_line(left, bottom, right, bottom, fill=COLORS["line"])

    def draw_risk_distribution(self, panel, distribution):
        canvas = tk.Canvas(panel, bg=COLORS["white"], highlightthickness=0)
        canvas.place(x=18, y=78, width=260, height=190)
        total = sum(item["count"] for item in distribution)
        start = 90
        colors = {"High": COLORS["red"], "Medium": COLORS["amber"], "Low": COLORS["green_light"]}
        for item in distribution:
            extent = item["count"] / total * 360
            canvas.create_arc(25, 12, 165, 152, start=start, extent=extent,
                              style="pieslice", outline=COLORS["white"],
                              fill=colors[item["name"]], width=2)
            start += extent
        canvas.create_oval(65, 52, 125, 112, fill=COLORS["white"], outline=COLORS["white"])
        canvas.create_text(95, 68, text=f"{total:,}", font=("Segoe UI", 18, "bold"),
                           fill=COLORS["ink"])
        canvas.create_text(95, 92, text="customers", font=("Segoe UI", 8),
                           fill=COLORS["muted"])
        legend_x = 180
        legend_y = 38
        for item in distribution:
            canvas.create_oval(legend_x, legend_y + 3, legend_x + 9, legend_y + 12,
                               fill=colors[item["name"]], outline="")
            canvas.create_text(legend_x + 18, legend_y + 8, text=item["name"],
                               anchor="w", fill=COLORS["ink"], font=("Segoe UI", 9))
            canvas.create_text(legend_x + 115, legend_y + 8, text=f"{item['count']:,}",
                               anchor="e", fill=COLORS["ink"], font=("Segoe UI", 9, "bold"))
            legend_y += 36

    def draw_priority(self, panel):
        rows = sentinel.customers(risk="High", limit=5)["customers"]
        panel.update_idletasks()
        table = ttk.Treeview(panel, columns=("customer", "risk", "segment", "contract"),
                             show="headings", style="S.Treeview")
        table_width = max(panel.winfo_width() - 36, 440)
        table.place(x=18, y=72, width=table_width, height=160)
        for column, text, width in [
            ("customer", "CUSTOMER", int(table_width * 0.39)),
            ("risk", "RISK SCORE", int(table_width * 0.17)),
            ("segment", "SEGMENT", int(table_width * 0.16)),
            ("contract", "CONTRACT", int(table_width * 0.28)),
        ]:
            table.heading(column, text=text)
            table.column(column, width=width, anchor="w")
        for row in rows:
            table.insert("", "end", iid=row["customerID"], values=[
                f"{row['name']}  ·  {row['customerID']}",
                f"{round(row['probability'] * 100)}%",
                row["tier"],
                row["contract"],
            ])
        table.bind("<Double-1>", lambda event: self.open_customer(event))

    def draw_signals(self, panel, signals):
        y = 82
        for signal in signals:
            tk.Label(panel, text=signal["name"], fg=COLORS["ink"], bg=COLORS["white"],
                     font=("Segoe UI", 9)).place(x=18, y=y)
            tk.Label(panel, text=f"{signal['value']}%", fg=COLORS["ink"], bg=COLORS["white"],
                     font=("Segoe UI", 9, "bold")).place(x=panel.winfo_width() - 55, y=y)
            track = tk.Frame(panel, bg="#343d40", height=6)
            track.place(x=18, y=y + 24, width=panel.winfo_width() - 36)
            fill = tk.Frame(track, bg=COLORS["green_light"], height=6)
            fill.place(x=0, y=0, width=max(10, int((panel.winfo_width() - 36) * signal["value"] / 100)))
            y += 39

    def show_customers(self):
        self.current_view = "customers"
        self.set_page_title("Customer risk profiles")
        self.clear_content()
        body = tk.Frame(self.content, bg=COLORS["canvas"])
        body.pack(fill="both", expand=True, padx=38, pady=26)

        toolbar = tk.Frame(body, bg=COLORS["canvas"], height=44)
        toolbar.pack(fill="x")
        tk.Label(toolbar, text="⌕", bg=COLORS["white"], fg=COLORS["muted"],
                 font=("Segoe UI", 12)).place(x=0, y=3, width=36, height=38)
        self.search_var = tk.StringVar()
        search = tk.Entry(toolbar, textvariable=self.search_var, bd=0,
                          relief="flat", fg=COLORS["ink"], bg=COLORS["white"],
                          font=("Segoe UI", 10), insertbackground=COLORS["ink"])
        search.place(x=36, y=3, width=300, height=38)
        search.bind("<KeyRelease>", lambda event: self.refresh_customer_table(table))

        risk_var = tk.StringVar(value="All")
        risk_frame = tk.Frame(toolbar, bg="#252e31")
        risk_frame.place(relx=1.0, x=0, y=3, anchor="ne")
        for label in ("All", "High", "Medium", "Low"):
            tk.Radiobutton(risk_frame, text=label, variable=risk_var, value=label,
                           indicatoron=False, bd=0, selectcolor="#354b4a",
                           activebackground="#354b4a", bg="#252e31",
                           fg=COLORS["muted"], padx=12, pady=8,
                           font=("Segoe UI", 9),
                           command=lambda: self.refresh_customer_table(table)).pack(side="left")

        panel = RoundedPanel(body, surface=COLORS["white"], border=COLORS["line"])
        panel.pack(fill="both", expand=True, pady=(12, 0))

        table = ttk.Treeview(panel, columns=("customer", "risk", "segment", "contract", "tenure", "monthly"),
                             show="headings", style="S.Treeview")
        table.pack(fill="both", expand=True, padx=14, pady=14)
        headings = [
            ("customer", "CUSTOMER", 260),
            ("risk", "RISK SCORE", 100),
            ("segment", "SEGMENT", 100),
            ("contract", "CONTRACT", 180),
            ("tenure", "TENURE", 100),
            ("monthly", "MONTHLY", 120),
        ]
        for column, text, width in headings:
            table.heading(column, text=text)
            table.column(column, width=width, anchor="w")
        table.bind("<Double-1>", lambda event: self.open_customer(event))
        self.customer_table = table
        self.risk_var = risk_var
        self.refresh_customer_table(table)

    def refresh_customer_table(self, table):
        if table is None:
            return
        for item in table.get_children():
            table.delete(item)
        risk = getattr(self, "risk_var", tk.StringVar(value="All")).get()
        search = getattr(self, "search_var", tk.StringVar(value="")).get()
        data = sentinel.customers(risk=risk, search=search, limit=300)["customers"]
        for row in data:
            table.insert("", "end", iid=row["customerID"], values=[
                f"{row['name']}  ·  {row['customerID']}",
                f"{round(row['probability'] * 100)}%",
                row["tier"],
                row["contract"],
                f"{row['tenure']} mo",
                f"${row['monthlyCharges']:,.2f}",
            ])

    def open_customer(self, event):
        table = event.widget
        selection = table.selection()
        if not selection:
            return
        customer_id = selection[0]
        data = sentinel.customer_detail(customer_id)

        dialog = tk.Toplevel(self)
        dialog.title("Customer risk profile")
        dialog.geometry("520x650")
        dialog.configure(bg=COLORS["white"])
        dialog.transient(self)

        row = data["customer"]
        tk.Label(dialog, text=f"Customer {customer_id[-4:]}", bg=COLORS["white"],
                 fg=COLORS["ink"], font=("Segoe UI", 19, "bold")).place(x=28, y=24)
        tk.Label(dialog, text=f"{customer_id} · {row['Contract']}", bg=COLORS["white"],
                 fg=COLORS["muted"], font=("Segoe UI", 9)).place(x=28, y=58)

        score = round(data["probability"] * 100)
        score_color = COLORS["red"] if score >= 70 else COLORS["amber"] if score >= 40 else COLORS["green_light"]
        canvas = tk.Canvas(dialog, width=120, height=120, bg=COLORS["white"], highlightthickness=0)
        canvas.place(x=28, y=94)
        canvas.create_oval(10, 10, 110, 110, fill="#343d40", outline="")
        canvas.create_arc(10, 10, 110, 110, start=90, extent=-score * 3.6,
                          style="pieslice", outline="", fill=score_color)
        canvas.create_oval(28, 28, 92, 92, fill=COLORS["white"], outline="")
        canvas.create_text(60, 58, text=f"{score}%", fill=COLORS["ink"],
                           font=("Segoe UI", 17, "bold"))
        tk.Label(dialog, text=f"{data['tier']} risk", bg=COLORS["white"],
                 fg=COLORS["ink"], font=("Segoe UI", 12, "bold")).place(x=170, y=125)
        tk.Label(dialog, text="Churn probability", bg=COLORS["white"],
                 fg=COLORS["muted"], font=("Segoe UI", 9)).place(x=170, y=148)

        y = 235
        tk.Label(dialog, text="RISK FACTORS", bg=COLORS["white"], fg=COLORS["muted"],
                 font=("Segoe UI", 8, "bold")).place(x=28, y=y)
        y += 28
        for factor in data["factors"]:
            color = COLORS["red"] if factor["impact"] == "high" else COLORS["amber"] if factor["impact"] == "medium" else COLORS["green_light"]
            dot = tk.Canvas(dialog, width=12, height=12, bg=COLORS["white"], highlightthickness=0)
            dot.place(x=28, y=y + 4)
            dot.create_oval(2, 2, 10, 10, fill=color, outline="")
            tk.Label(dialog, text=factor["name"], bg=COLORS["white"], fg=COLORS["ink"],
                     font=("Segoe UI", 9, "bold")).place(x=48, y=y)
            tk.Label(dialog, text=factor["detail"], bg=COLORS["white"], fg=COLORS["muted"],
                     font=("Segoe UI", 8)).place(x=48, y=y + 17)
            y += 52

        tk.Label(dialog, text="RECOMMENDED INTERVENTIONS", bg=COLORS["white"],
                 fg=COLORS["muted"], font=("Segoe UI", 8, "bold")).place(x=28, y=y)
        y += 28
        for action in data["interventions"]:
            card = RoundedPanel(dialog, surface="#252e31", border=COLORS["line"], radius=12)
            card.place(x=28, y=y, width=464, height=66)
            tk.Label(card, text=action["title"], bg="#252e31", fg=COLORS["ink"],
                     font=("Segoe UI", 9, "bold")).place(x=12, y=8)
            tk.Label(card, text=action["reason"], bg="#252e31", fg=COLORS["muted"],
                     font=("Segoe UI", 8), wraplength=420, justify="left").place(x=12, y=27)
            tk.Label(card, text=action["channel"], bg="#354b4a", fg=COLORS["green"],
                     font=("Segoe UI", 8, "bold"), padx=7, pady=3).place(relx=1.0, x=-12, y=8, anchor="ne")
            y += 76

    def show_interventions(self):
        self.current_view = "interventions"
        self.set_page_title("Intervention intelligence")
        self.clear_content()
        body = tk.Frame(self.content, bg=COLORS["canvas"])
        body.pack(fill="both", expand=True, padx=38, pady=26)

        heading = tk.Frame(body, bg=COLORS["canvas"])
        heading.pack(fill="x", pady=(0, 14))
        tk.Label(heading, text="RECOMMENDED ACTIONS", fg=COLORS["muted"],
                 bg=COLORS["canvas"], font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(heading, text="Intervention intelligence", fg=COLORS["ink"],
                 bg=COLORS["canvas"], font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(3, 0))

        actions = [
            ("✦", "Priority retention outreach", "Personal outreach for customers with a churn probability above 70%.", "Retention team", "High-risk segment"),
            ("↗", "Contract conversion campaign", "Offer tailored incentives to month-to-month subscribers.", "Customer success", "High value"),
            ("◎", "Payment friction review", "Prompt electronic-check customers with a seamless payment-method change.", "Billing operations", "Medium risk"),
            ("⌁", "Early-life onboarding", "Re-engage customers in their first twelve months with guided setup.", "Onboarding", "Low tenure"),
            ("◇", "Plan value consultation", "Review monthly value and package fit for high-charge accounts.", "Account management", "Value"),
            ("✓", "Technical support check-in", "Resolve open service concerns before risk escalates.", "Support", "Engagement"),
        ]
        grid = tk.Frame(body, bg=COLORS["canvas"])
        grid.pack(fill="both", expand=True)
        body.update_idletasks()
        width = max(280, (body.winfo_width() - 28) // 3)
        for index, (icon, action_title, text, owner, segment) in enumerate(actions):
            row, column = divmod(index, 3)
            card = RoundedPanel(grid, surface=COLORS["white"], border=COLORS["line"])
            card.place(x=column * (width + 14), y=row * 218, width=width, height=204)
            tk.Label(card, text=icon, bg="#354b4a", fg=COLORS["green"],
                     font=("Segoe UI", 14), width=3, height=1).place(x=16, y=16)
            tk.Label(card, text=segment, bg="#3b3528", fg="#e1bd73",
                     font=("Segoe UI", 8, "bold"), padx=8, pady=4).place(relx=1.0, x=-16, y=16, anchor="ne")
            tk.Label(card, text=action_title, bg=COLORS["white"], fg=COLORS["ink"],
                     font=("Segoe UI", 13, "bold"), wraplength=width - 32,
                     justify="left").place(x=16, y=62)
            tk.Label(card, text=text, bg=COLORS["white"], fg=COLORS["muted"],
                     font=("Segoe UI", 9), wraplength=width - 32,
                     justify="left").place(x=16, y=96)
            tk.Frame(card, bg=COLORS["line"], height=1).place(x=16, y=158,
                                                              width=width - 32)
            tk.Label(card, text=owner, bg=COLORS["white"], fg=COLORS["muted"],
                     font=("Segoe UI", 8)).place(x=16, y=170)
            tk.Label(card, text="Recommended", bg=COLORS["white"], fg=COLORS["green"],
                     font=("Segoe UI", 8, "bold")).place(relx=1.0, x=-16, y=170, anchor="ne")

    def show_models(self):
        self.current_view = "models"
        self.set_page_title("Model evaluation center")
        self.clear_content()
        body = tk.Frame(self.content, bg=COLORS["canvas"])
        body.pack(fill="both", expand=True, padx=38, pady=26)
        panel = RoundedPanel(body, surface=COLORS["white"], border=COLORS["line"])
        panel.pack(fill="both", expand=True)

        tk.Label(panel, text="MODEL EVALUATION", fg=COLORS["muted"], bg=COLORS["white"],
                 font=("Segoe UI", 8, "bold")).place(x=20, y=18)
        tk.Label(panel, text="Recorded model comparison", fg=COLORS["ink"], bg=COLORS["white"],
                 font=("Segoe UI", 15, "bold")).place(x=20, y=38)
        validate_button = tk.Button(panel, text="Run independent validation",
                                    command=lambda: self.run_validation(validate_button),
                                    bg="#354b4a", fg=COLORS["green"], bd=0, relief="flat",
                                    padx=14, pady=8, cursor="hand2",
                                    font=("Segoe UI", 9, "bold"))
        validate_button.place(relx=1.0, x=-20, y=36, anchor="ne")

        notice = tk.Label(panel, text="Previously recorded results should be independently revalidated before publication.",
                          bg="#39352c", fg="#dccb9e", font=("Segoe UI", 9),
                          padx=12, pady=10, anchor="w")
        notice.place(x=20, y=86, width=panel.winfo_width() - 40)
        panel.bind("<Configure>", lambda event: notice.place(width=event.width - 40))

        table = ttk.Treeview(panel, columns=("model", "auc", "precision", "recall", "f1"),
                             show="headings", style="S.Treeview")
        table.place(x=20, y=142, width=panel.winfo_width() - 40, height=300)
        panel.bind("<Configure>", lambda event: table.place(width=event.width - 40))
        headings = [
            ("model", "MODEL", 260),
            ("auc", "ROC-AUC", 140),
            ("precision", "PRECISION", 140),
            ("recall", "RECALL", 140),
            ("f1", "F1", 140),
        ]
        for column, text, width in headings:
            table.heading(column, text=text)
            table.column(column, width=width, anchor="w")
        self.model_table = table
        self.model_notice = notice
        self.fill_models(sentinel.models()["models"])

    def fill_models(self, models):
        for item in self.model_table.get_children():
            self.model_table.delete(item)
        for model in models:
            self.model_table.insert("", "end", values=[
                f"{model['model']}  ·  {model['status']}",
                f"{model['roc_auc']:.4f}",
                f"{model['precision']:.4f}",
                f"{model['recall']:.4f}",
                f"{model['f1']:.4f}",
            ])

    def run_validation(self, button):
        button.configure(state="disabled", text="Validating...")

        def validate():
            try:
                result = sentinel.revalidate_models()
                self.after(0, lambda: self.validation_complete(button, result))
            except Exception as error:
                self.after(0, lambda: self.validation_failed(button, error))

        threading.Thread(target=validate, daemon=True).start()

    def validation_complete(self, button, result):
        self.fill_models(result["models"])
        self.model_notice.configure(
            text="Independent held-out validation complete using a 20% test split and random state 42."
        )
        button.configure(state="normal", text="Run independent validation")

    def validation_failed(self, button, error):
        button.configure(state="normal", text="Run independent validation")
        messagebox.showerror("Validation failed", str(error))

    def import_csv(self):
        path = filedialog.askopenfilename(
            title="Import customer CSV",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            result = sentinel.load_dataset(path)
            self.data_source = Path(path)
            messagebox.showinfo(
                "Dataset imported",
                f"Loaded {result['rows']:,} rows and {result['columns']} columns.",
            )
            if self.current_view:
                self.switch_view(self.current_view)
        except Exception as error:
            messagebox.showerror("Could not import dataset", str(error))


if __name__ == "__main__":
    SentinelApp().mainloop()
