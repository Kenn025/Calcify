#!/usr/bin/env python3
"""
Final Scientific Calculator (8x5 Layout, Continuous Compute)
- Dark/Light mode (persistent)
- Smooth slide-up rounded history container
- Formatted operations
- Real-time comma formatting for numbers
- Continuous computation like real calculators (8+8=16 then +3=19)
"""
import tkinter as tk
from decimal import Decimal, getcontext, DivisionByZero
import math, ast, operator, os, re

getcontext().prec = 50
THEME_FILE = "theme_config.txt"

# === SAFE EVALUATOR ===
_BIN_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub,
    ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.Pow: operator.pow, ast.Mod: operator.mod
}
_UNARY_OPS = {ast.UAdd: lambda x: x, ast.USub: operator.neg}

def _to_decimal(x): return Decimal(str(x))
def _sin(x): return Decimal(str(math.sin(float(x))))
def _cos(x): return Decimal(str(math.cos(float(x))))
def _tan(x): return Decimal(str(math.tan(float(x))))
def _asin(x): return Decimal(str(math.asin(float(x))))
def _acos(x): return Decimal(str(math.acos(float(x))))
def _atan(x): return Decimal(str(math.atan(float(x))))
def _sqrt(x):
    if float(x) < 0: raise ValueError("sqrt of negative")
    return Decimal(str(math.sqrt(float(x))))
def _ln(x):
    if float(x) <= 0: raise ValueError("ln domain error")
    return Decimal(str(math.log(float(x))))
def _log10(x):
    if float(x) <= 0: raise ValueError("log10 domain error")
    return Decimal(str(math.log10(float(x))))
def _exp(x): return Decimal(str(math.exp(float(x))))
def _fact(x):
    xi = int(float(x))
    if xi < 0 or float(x) != xi:
        raise ValueError("factorial domain error")
    return Decimal(math.factorial(xi))
def _radians(x): return Decimal(str(math.radians(float(x))))
def _degrees(x): return Decimal(str(math.degrees(float(x))))
def _abs(x): return Decimal(str(abs(float(x))))

_ALLOWED_FUNCS = {
    'sin': _sin, 'cos': _cos, 'tan': _tan, 'asin': _asin, 'acos': _acos, 'atan': _atan,
    'sqrt': _sqrt, 'ln': _ln, 'log': _log10, 'exp': _exp, 'fact': _fact,
    'radians': _radians, 'degrees': _degrees, 'abs': _abs
}
_CONSTANTS = {'pi': Decimal(str(math.pi)), 'e': Decimal(str(math.e))}

class SafeEvaluator(ast.NodeVisitor):
    def visit(self, node):
        method = 'visit_' + node.__class__.__name__
        return getattr(self, method, self.generic_visit)(node)
    def visit_Expression(self, node): return self.visit(node.body)
    def visit_Constant(self, node): return Decimal(str(node.value))
    def visit_BinOp(self, node):
        l, r = self.visit(node.left), self.visit(node.right)
        func = _BIN_OPS.get(type(node.op))
        if not func: raise ValueError("Unsupported op")
        try: return _to_decimal(func(l, r))
        except DivisionByZero: raise ZeroDivisionError('division by zero')
    def visit_UnaryOp(self, node): return _UNARY_OPS[type(node.op)](self.visit(node.operand))
    def visit_Call(self, node):
        if not isinstance(node.func, ast.Name): raise ValueError("function not allowed")
        f = node.func.id
        if f not in _ALLOWED_FUNCS: raise ValueError("function not allowed")
        return _ALLOWED_FUNCS[f](*[self.visit(a) for a in node.args])
    def visit_Name(self, node):
        if node.id in _CONSTANTS: return _CONSTANTS[node.id]
        raise ValueError(f"Unknown identifier: {node.id}")

def safe_eval(expr: str) -> Decimal:
    expr = expr.replace('^', '**')
    tree = ast.parse(expr, mode='eval')
    return SafeEvaluator().visit(tree.body)

# === MAIN CALCULATOR ===
class Calculator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Scientific Calculator")
        self.geometry("520x720")
        self.resizable(False, False)

        self._expr_raw, self._last_answer, self._last_operator = '', None, ''
        self._memory, self._history = Decimal('0'), []
        self.history_win, self.overlay_win = None, None

        self._themes = {
            'Light': {'bg': '#f3f4f6', 'fg': '#111827', 'btn': '#ffffff', 'accent': '#3b82f6',
                      'entry_bg': '#ffffff', 'entry_fg': '#111827', 'top_bg': '#f3f4f6'},
            'Dark': {'bg': '#1f2937', 'fg': '#f3f4f6', 'btn': '#374151', 'accent': '#60a5fa',
                     'entry_bg': '#111827', 'entry_fg': '#f9fafb', 'top_bg': '#1f2937'}
        }

        self.is_dark = self._load_theme_state()
        self._build_ui()
        self._apply_theme()
        self._bind_keys()

    # === THEME ===
    def _load_theme_state(self):
        if os.path.exists(THEME_FILE):
            try:
                with open(THEME_FILE, "r") as f:
                    return f.read().strip().lower() == "dark"
            except:
                return False
        return False

    def _save_theme_state(self):
        with open(THEME_FILE, "w") as f:
            f.write("dark" if self.is_dark else "light")

    def toggle_theme(self):
        self.is_dark = not self.is_dark
        self._apply_theme()
        self._save_theme_state()
        self.theme_btn.config(text='🔆' if self.is_dark else '🌙')

    # === BUILD UI ===
    def _build_ui(self):
        self.top = tk.Frame(self, bd=0)
        self.top.pack(fill='x', padx=10, pady=(6, 4))
        self.theme_btn = tk.Button(self.top, text='🔆' if self.is_dark else '🌙',
                                   font=('Segoe UI Emoji', 16), bd=0, relief='flat', cursor='hand2',
                                   command=self.toggle_theme)
        self.theme_btn.pack(side='left')
        self.history_btn = tk.Button(self.top, text='🕘', font=('Segoe UI Emoji', 16),
                                     bd=0, relief='flat', cursor='hand2', command=self._open_history)
        self.history_btn.pack(side='right')

        self.expr_var = tk.StringVar(value='')
        self.expr_label = tk.Label(self, textvariable=self.expr_var, anchor='e',
                                   font=('Segoe UI', 12), padx=15, bd=0)
        self.expr_label.pack(fill='x')

        self.display_var = tk.StringVar(value='0')
        self.display = tk.Entry(self, textvariable=self.display_var, font=('Segoe UI', 28, 'bold'),
                                justify='right', relief='flat', bd=12,
                                readonlybackground='white', state='readonly')
        self.display.pack(fill='x', padx=16, pady=(4, 8), ipady=10)

        self.btn_frame = tk.Frame(self)
        self.btn_frame.pack(expand=True, fill='both', padx=12, pady=6)

        # === Buttons layout (swapped e and +) ===
        buttons = [
            ('MC','mc'), ('MR','mr'), ('M+','mplus'), ('M-','mminus'), ('C','clear'),
            ('sin','sin('), ('cos','cos('), ('tan','tan('), ('(', '('), (')', ')'),
            ('ln','ln('), ('log','log('), ('exp','exp('), ('√','sqrt('), ('^','^'),
            ('7','7'), ('8','8'), ('9','9'), ('÷','/'), ('⌫','back'),
            ('4','4'), ('5','5'), ('6','6'), ('×','*'), ('%','/100'),
            ('1','1'), ('2','2'), ('3','3'), ('−','-'), ('π','pi'),
            ('0','0'), ('.','.'), ('e','e'), ('+','+'), ('fact','fact('),
            ('abs','abs('), ('rad','radians('), ('deg','degrees('), ('ans','ans'), ('=','=')
        ]

        r = c = 0
        for label, token in buttons:
            tk.Button(self.btn_frame, text=label, font=('Segoe UI', 12, 'bold'),
                      relief='flat', bd=0, cursor='hand2',
                      command=lambda t=token: self._on_button(t))\
                .grid(row=r, column=c, sticky='nsew', padx=4, pady=4, ipadx=4, ipady=10)
            self.btn_frame.grid_columnconfigure(c, weight=1)
            self.btn_frame.grid_rowconfigure(r, weight=1)
            c += 1
            if c >= 5:
                c, r = 0, r + 1

    # === APPLY THEME ===
    def _apply_theme(self):
        theme = 'Dark' if self.is_dark else 'Light'
        c = self._themes[theme]
        self.configure(bg=c['bg'])
        self.top.configure(bg=c['top_bg'])
        self.expr_label.configure(bg=c['top_bg'], fg='#9ca3af')
        self.display.configure(readonlybackground=c['entry_bg'], fg=c['entry_fg'])
        self.btn_frame.configure(bg=c['bg'])
        for w in self.btn_frame.winfo_children():
            w.configure(bg=c['btn'], fg=c['fg'], activebackground=c['accent'], activeforeground='white')
        for b in (self.theme_btn, self.history_btn):
            b.configure(bg=c['top_bg'], fg=c['fg'], activebackground=c['accent'])

    # === UTILITIES ===
    def _format_numbers(self, expr):
        def repl(m):
            num = m.group(0)
            if '.' in num:
                left, right = num.split('.', 1)
                left = f"{int(left):,}" if left else "0"
                return f"{left}.{right}"
            return f"{int(num):,}"
        return re.sub(r'\b\d+(\.\d+)?\b', repl, expr)

    def _prettify_expression(self, raw):
        return raw.replace('*','×').replace('/','÷').replace('-','−').replace('sqrt(','√(')

    # === KEYS ===
    def _bind_keys(self):
        self.bind('<Return>', lambda e: self._evaluate())
        self.bind('<BackSpace>', lambda e: self._back())
        for ch in '0123456789.+-*/()%^':
            self.bind(ch, lambda e, ch=ch: self._type(ch))
        self.bind('<Escape>', lambda e: self._close_history())

    # === INPUT LOGIC ===
    def _type(self, ch):
        self._expr_raw += ch
        self._update_display()

    def _on_button(self, token):
        if token == 'clear':
            self._expr_raw = ''
            self._update_display()
            return
        if token == '=':
            self._evaluate()
            return
        if token == 'back':
            self._back()
            return
        if token in ('mc','mr','mplus','mminus'):
            self._memory_ops(token)
            return
        if token in ['+','-','*','/','^','%']:
            if self._last_answer is not None and not self._expr_raw:
                self._expr_raw = str(self._last_answer) + token
            else:
                self._expr_raw += token
            self._last_operator = token
            self._update_display()
            return
        if token == 'ans' and self._last_answer:
            self._expr_raw += str(self._last_answer)
            self._update_display()
            return
        self._expr_raw += token
        self._update_display()

    def _back(self):
        if self._expr_raw:
            self._expr_raw = self._expr_raw[:-1]
            self._update_display()

    def _evaluate(self):
        if not self._expr_raw and self._last_operator and self._last_answer is not None:
            # repeat last operation
            self._expr_raw = f"{self._last_answer}{self._last_operator}{self._last_operand}"
        try:
            result = safe_eval(self._expr_raw)
            result_str = f"{result:,}" if result == result.to_integral() else f"{result:,f}".rstrip('0').rstrip('.')
            self.display_var.set(result_str)
            # store last operator and operand for continuous computation
            match = re.search(r'([\+\-\*/\^%])([0-9\.]+)$', self._expr_raw)
            if match:
                self._last_operator = match.group(1)
                self._last_operand = match.group(2)
            self._last_answer = Decimal(str(result))
            self._history.append((self._prettify_expression(self._format_numbers(self._expr_raw)), result_str))
            self._expr_raw = ''
        except Exception:
            self.display_var.set('Error')
            self._expr_raw = ''

    def _memory_ops(self, op):
        try:
            val = safe_eval(self._expr_raw) if self._expr_raw else Decimal('0')
        except:
            return
        if op == 'mc': self._memory = Decimal('0')
        elif op == 'mr': self._expr_raw += str(self._memory)
        elif op == 'mplus': self._memory += val
        elif op == 'mminus': self._memory -= val
        self._update_display()

    def _update_display(self):
        formatted = self._format_numbers(self._expr_raw)
        self.display_var.set(self._prettify_expression(formatted) or '0')

    # === HISTORY PANEL ===
    def _open_history(self):
        if self.history_win and tk.Toplevel.winfo_exists(self.history_win): return
        x,y,w,h=self.winfo_rootx(),self.winfo_rooty(),self.winfo_width(),self.winfo_height()
        self.overlay_win=tk.Toplevel(self)
        self.overlay_win.overrideredirect(True)
        self.overlay_win.configure(bg='black')
        self.overlay_win.geometry(f"{w}x{h}+{x}+{y}")
        self.overlay_win.attributes('-alpha',0)
        self.overlay_win.lift(self)
        def fade_in(a=0):
            if a>=0.35: self.overlay_win.attributes('-alpha',0.35); return
            self.overlay_win.attributes('-alpha',a)
            self.after(10,lambda:fade_in(a+0.05))
        fade_in()
        self.overlay_win.bind("<Button-1>",lambda e:self._close_history())
        self.history_win=tk.Toplevel(self)
        self.history_win.overrideredirect(True)
        hw,hh=w,int(h*0.52)
        start_y,end_y=y+h,y+h-hh
        self.history_win.geometry(f"{hw}x{hh}+{x}+{start_y}")
        theme='Dark' if self.is_dark else 'Light'
        bg_color=self._themes[theme]['btn'] if self.is_dark else '#ffffff'
        canvas=tk.Canvas(self.history_win,width=hw,height=hh,highlightthickness=0,bg=bg_color)
        canvas.pack(fill='both',expand=True)
        r=20
        canvas.create_rectangle(0,r,hw,hh,fill=bg_color,outline=bg_color)
        canvas.create_arc((0,0,r*2,r*2),start=90,extent=90,fill=bg_color,outline=bg_color)
        canvas.create_arc((hw-r*2,0,hw,r*2),start=0,extent=90,fill=bg_color,outline=bg_color)
        canvas.create_rectangle(r,0,hw-r,r,fill=bg_color,outline=bg_color)
        content=tk.Frame(self.history_win,bg=bg_color)
        canvas.create_window((0,0),anchor='nw',window=content,width=hw,height=hh)
        header=tk.Frame(content,bg=bg_color)
        header.pack(fill='x',padx=12,pady=8)
        tk.Label(header,text='Calculation History',font=('Segoe UI',12,'bold'),
                 bg=bg_color,fg=self._themes[theme]['fg']).pack(side='left')
        tk.Button(header,text='🗑️',bg=bg_color,bd=0,cursor='hand2',
                  fg=self._themes[theme]['fg'],activebackground=self._themes[theme]['accent'],
                  command=self._delete_history).pack(side='right')
        self.history_container=tk.Frame(content,bg=bg_color)
        self.history_container.pack(fill='both',expand=True,padx=12,pady=(0,12))
        self.history_listbox=tk.Listbox(self.history_container,activestyle='none',
                                        font=('Consolas',12),bg=bg_color,
                                        fg=self._themes[theme]['fg'])
        self.history_listbox.bind('<Double-Button-1>',lambda e:self._use_selected_history())
        self._empty_label=tk.Label(self.history_container,text="There's no history yet.",
                                   font=('Segoe UI',12),bg=bg_color,fg='#9ca3af',anchor='center')
        self._refresh_history_listbox()
        steps,dy=12,(start_y-end_y)/12
        def animate(s=0):
            nonlocal start_y
            if s>=steps:
                self.history_win.geometry(f"{hw}x{hh}+{x}+{int(end_y)}");return
            start_y-=dy
            self.history_win.geometry(f"{hw}x{hh}+{x}+{int(start_y)}")
            self.after(12,lambda:animate(s+1))
        animate()
        self.overlay_win.lift(self)
        self.history_win.lift(self.overlay_win)

    def _refresh_history_listbox(self):
        for w in self.history_container.winfo_children(): w.pack_forget()
        if not self._history:
            self._empty_label.pack(expand=True)
        else:
            self.history_listbox.delete(0,tk.END)
            for expr,res in reversed(self._history):
                self.history_listbox.insert(tk.END,f"{expr} = {res}")
            self.history_listbox.pack(fill='both',expand=True)

    def _use_selected_history(self):
        sel=self.history_listbox.curselection()
        if not sel:return
        idx=len(self._history)-1-sel[0]
        expr,_=self._history[idx]
        expr=expr.replace('×','*').replace('÷','/').replace('−','-').replace(',','')
        self._expr_raw=expr
        self._update_display()
        self._close_history()

    def _delete_history(self):
        sel=self.history_listbox.curselection()
        if sel:
            idx=len(self._history)-1-sel[0]
            del self._history[idx]
        else:
            self._history.clear()
        self._refresh_history_listbox()

    def _close_history(self):
        if not self.history_win:return
        x,y,w,h=self.winfo_rootx(),self.winfo_rooty(),self.winfo_width(),self.winfo_height()
        hw,hh=w,int(h*0.52)
        start_y,end_y=y+h-hh,y+h
        steps,dy=12,(end_y-start_y)/12
        def slide(s=0):
            nonlocal start_y
            if s>=steps:
                self.history_win.destroy()
                self.overlay_win.destroy()
                self.history_win=self.overlay_win=None
                return
            start_y+=dy
            self.history_win.geometry(f"{hw}x{hh}+{x}+{int(start_y)}")
            self.after(12,lambda:slide(s+1))
        slide()


if __name__ == "__main__":
    Calculator().mainloop()
