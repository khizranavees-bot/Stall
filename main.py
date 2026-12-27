from kivy.app import App
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.storage.jsonstore import JsonStore
from kivy.graphics import Color, RoundedRectangle, Rectangle
from datetime import datetime

ITEMS = ["A", "B", "C", "D", "E", "F"]
PRICE = 200
GREEN = (0.11, 0.55, 0.32, 1)
GREY = (0.55, 0.55, 0.55, 1)
LIGHT = (0.93, 0.98, 0.94, 1)
WHITE = (1, 1, 1, 1)
DARK = (0.1, 0.2, 0.15, 1)

Window.clearcolor = LIGHT


class Card(BoxLayout):
    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas.before:
            Color(*WHITE)
            self.bg = RoundedRectangle(radius=[dp(14)])
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        self.bg.pos = self.pos
        self.bg.size = self.size


class RoundButton(Button):
    def __init__(self, fill=GREEN, **kw):
        super().__init__(**kw)
        self.background_normal = ""
        self.background_color = (0, 0, 0, 0)
        self.color = WHITE
        self.bold = True
        self.font_size = sp(22)
        with self.canvas.before:
            Color(*fill)
            self.bg = RoundedRectangle(radius=[dp(14)])
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        self.bg.pos = self.pos
        self.bg.size = self.size


class BillApp(App):
    def build(self):
        self.store = JsonStore("bills.json")
        self.qty = {n: 0 for n in ITEMS}
        self.qty_labels = {}
        root = BoxLayout(orientation="vertical", spacing=dp(10))

        header = BoxLayout(size_hint_y=None, height=dp(70))
        with header.canvas.before:
            Color(*GREEN)
            self.hbg = Rectangle()
        header.bind(pos=lambda w, v: setattr(self.hbg, "pos", v),
                    size=lambda w, v: setattr(self.hbg, "size", v))
        header.add_widget(Label(text="My Stall", font_size=sp(26), bold=True, color=WHITE))
        root.add_widget(header)

        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=dp(8), padding=dp(12), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for name in ITEMS:
            card = Card(size_hint_y=None, height=dp(72), padding=dp(8), spacing=dp(8))
            card.add_widget(Label(text=f"{name}  Rs {PRICE}", color=DARK,
                                  font_size=sp(20), size_hint_x=0.35))
            minus = RoundButton(text="<", fill=GREY, size_hint_x=0.2)
            minus.bind(on_press=lambda w, n=name: self.change(n, -1))
            count = Label(text="0", color=DARK, font_size=sp(28), bold=True, size_hint_x=0.25)
            self.qty_labels[name] = count
            plus = RoundButton(text=">", size_hint_x=0.2)
            plus.bind(on_press=lambda w, n=name: self.change(n, 1))
            card.add_widget(minus)
            card.add_widget(count)
            card.add_widget(plus)
            grid.add_widget(card)
        scroll.add_widget(grid)
        root.add_widget(scroll)

        self.total_label = Label(text="Total: Rs 0", font_size=sp(30), bold=True,
                                 color=GREEN, size_hint_y=None, height=dp(60))
        root.add_widget(self.total_label)

        buttons = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(10),
                            padding=[dp(12), 0, dp(12), 0])
        save = RoundButton(text="Save Bill", size_hint_x=0.4)
        save.bind(on_press=self.save_bill)
        clear = RoundButton(text="Clear", fill=GREY, size_hint_x=0.25)
        clear.bind(on_press=self.clear_all)
        report = RoundButton(text="Report", fill=(0.1, 0.4, 0.7, 1), size_hint_x=0.35)
        report.bind(on_press=self.show_report)
        buttons.add_widget(save)
        buttons.add_widget(clear)
        buttons.add_widget(report)
        root.add_widget(buttons)

        self.today_label = Label(text=self.today_text(), font_size=sp(18),
                                 color=DARK, size_hint_y=None, height=dp(50))
        root.add_widget(self.today_label)
        return root

    def total(self):
        return sum(self.qty.values()) * PRICE

    def change(self, name, delta):
        self.qty[name] = max(0, self.qty[name] + delta)
        self.qty_labels[name].text = str(self.qty[name])
        self.total_label.text = f"Total: Rs {self.total()}"

    def clear_all(self, *a):
        for n in ITEMS:
            self.qty[n] = 0
            self.qty_labels[n].text = "0"
        self.total_label.text = "Total: Rs 0"

    def save_bill(self, *a):
        if self.total() == 0:
            return
        key = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.store.put(key, items=dict(self.qty), total=self.total())
        self.clear_all()
        self.today_label.text = self.today_text()

    def today_keys(self):
        today = datetime.now().strftime("%Y-%m-%d")
        return [k for k in self.store.keys() if k.startswith(today)]

    def today_text(self):
        keys = self.today_keys()
        s = sum(self.store.get(k)["total"] for k in keys)
        return f"Today: {len(keys)} bills, Rs {s}"

    def report_text(self):
        today = datetime.now().strftime("%Y-%m-%d")
        keys = self.today_keys()
        sold = {n: 0 for n in ITEMS}
        grand = 0
        for k in keys:
            bill = self.store.get(k)
            grand += bill["total"]
            for n in ITEMS:
                sold[n] += bill["items"].get(n, 0)
        lines = [f"Report for {today}", f"Bills: {len(keys)}", ""]
        for n in ITEMS:
            lines.append(f"{n}: {sold[n]} sold   Rs {sold[n] * PRICE}")
        lines.append("")
        lines.append(f"Grand total: Rs {grand}")
        return "\n".join(lines), today

    def show_report(self, *a):
        text, today = self.report_text()
        with open(f"report_{today}.txt", "w", encoding="utf-8") as f:
            f.write(text)
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(Label(text=text, font_size=sp(20), color=WHITE))
        close = RoundButton(text="Close", size_hint_y=None, height=dp(56))
        box.add_widget(close)
        pop = Popup(title="Today's report", content=box, size_hint=(0.9, 0.8))
        close.bind(on_press=pop.dismiss)
        pop.open()


BillApp().run()