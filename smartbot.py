import tkinter as tk
from tkinter import scrolledtext, messagebox
import wikipedia
from wikipedia import DisambiguationError, PageError
from collections import deque
import re
import os
import subprocess
import math
import ast
import operator
from gtts import gTTS
from playsound import playsound
import tempfile
import threading

# NOTE: pyttsx3 removed — it was initialized but never used (gTTS handles all TTS)
# NOTE: duplicate `import os` removed

# ===== Linked List for Chat History (DSA component) =====

class Node:
    def __init__(self, data):
        self.data = data
        self.next = None

class ChatHistoryLinkedList:
    def __init__(self):
        self.head = None

    def append(self, message):
        new_node = Node(message)
        if not self.head:
            self.head = new_node
        else:
            current = self.head
            while current.next:
                current = current.next
            current.next = new_node

    def display(self):
        messages = []
        current = self.head
        while current:
            messages.append(current.data)
            current = current.next
        return "\n".join(messages)

# ===== Globals =====

# queue_history kept as DSA component; used to mirror appends alongside linked list
queue_history = deque()
linked_list_history = ChatHistoryLinkedList()
history_file = "chat_history.txt"

# Open history file once in append mode and keep it open for the session
_history_fh = open(history_file, "a", encoding="utf-8")

# ===== Utility =====

def speak(text):
    """Speak text using gTTS in a background thread so the UI never blocks."""
    def run():
        try:
            tts = gTTS(text=text, lang='en')
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
                temp_path = fp.name
            tts.save(temp_path)
            playsound(temp_path)
            os.remove(temp_path)
        except Exception as e:
            print(f"[Voice Error] {e}")
    threading.Thread(target=run, daemon=True).start()

def append_message_to_file(message):
    """Write a message to the persistent history file."""
    _history_fh.write(message + "\n")
    _history_fh.flush()  # ensure it's written immediately without closing/reopening

def record(message):
    """Add a message to all three history stores: file, linked list, and deque."""
    append_message_to_file(message)
    linked_list_history.append(message)
    queue_history.append(message)

# ===== Safe Math Evaluator (replaces unsafe eval()) =====

_ALLOWED_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}

def _safe_eval(node):
    """Recursively evaluate an AST node using only whitelisted operators."""
    if isinstance(node, ast.Expression):
        return _safe_eval(node.body)
    elif isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    elif isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in _ALLOWED_OPS:
            raise ValueError(f"Unsupported operator: {op_type}")
        return _ALLOWED_OPS[op_type](_safe_eval(node.left), _safe_eval(node.right))
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_safe_eval(node.operand)
    else:
        raise ValueError(f"Unsupported expression type: {type(node)}")

def safe_math_eval(expr: str):
    """Parse and evaluate a pure arithmetic expression safely (no eval())."""
    try:
        tree = ast.parse(expr.strip(), mode='eval')
        return _safe_eval(tree)
    except Exception:
        return None

# ===== Ollama Code Generation (runs in background thread) =====

def generate_code_with_ollama(task_desc, callback):
    """
    Run Ollama in a background thread to avoid freezing the UI.
    Calls callback(result_string) when done.
    """
    def run():
        try:
            result = subprocess.run(
                ["ollama", "run", "codellama"],
                input=task_desc.encode(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=120  # 2-minute timeout — prevents indefinite UI hang
            )
            output = result.stdout.decode().strip()
            callback(output if output else "⚠️ Ollama returned an empty response.")
        except FileNotFoundError:
            callback("⚠️ Ollama not found — please install it from https://ollama.com/download.")
        except subprocess.TimeoutExpired:
            callback("⚠️ Code generation timed out. Ollama may be busy or the model is too slow.")
        except Exception as e:
            callback(f"⚠️ Error while generating code: {e}")
    threading.Thread(target=run, daemon=True).start()

def is_code_request(text):
    text_lower = text.lower()
    return bool(re.search(
        r'\b(write|code|program|function|script|algorithm|make|generate|create|implement)\b',
        text_lower
    ))

# ===== Wikipedia Helper =====

def clean_query(text):
    text = text.lower().strip()
    text = re.sub(
        r'^(who|what|where|when|why|how|tell me about|define|explain|describe'
        r'|give me information on|write about|give details on|say something about)\s+',
        '',
        text
    )
    text = re.sub(r'\?$', '', text)
    return text.strip()

def get_wikipedia_summary(query):
    query = query.strip()
    if not query:
        return "Please enter a search term."
    query = clean_query(query).rstrip("?.! ")
    try:
        return wikipedia.summary(query, sentences=2)
    except DisambiguationError as e:
        options = e.options[:5]
        return f"Your query is ambiguous. Did you mean: {', '.join(options)}?"
    except PageError:
        words = query.split()
        if len(words) > 3:
            short_query = " ".join(words[:3])
            try:
                return wikipedia.summary(short_query, sentences=2)
            except Exception:
                return "Sorry, I couldn't find an answer to that question."
        return "Sorry, no Wikipedia page was found for that query."
    except Exception as ex:
        return f"An error occurred while searching Wikipedia: {ex}"

# ===== Math Logic =====

def handle_math_query(query):
    query_lower = query.lower().strip()

    # Safe arithmetic expression (e.g. "12 * (3 + 4)")
    # Only attempt if the input looks like a pure arithmetic expression
    if re.match(r'^[\d\s\+\-\*\/\(\)\.]+$', query_lower.replace(" ", "")):
        result = safe_math_eval(query_lower)
        if result is not None:
            return f"The result is {result}"

    numbers = re.findall(r'-?\d+(?:\.\d+)?', query_lower)
    nums = [float(n) for n in numbers] if numbers else []

    if "factorial" in query_lower:
        n = int(nums[0]) if nums else 0
        return f"The factorial of {n} is {math.factorial(n)}"

    if "power" in query_lower or "raised" in query_lower or "^" in query_lower:
        if len(nums) >= 2:
            return f"{nums[0]} raised to {nums[1]} is {nums[0] ** nums[1]}"

    if "square root" in query_lower or "sqrt" in query_lower:
        if nums:
            return f"The square root of {nums[0]} is {math.sqrt(nums[0])}"

    if "average" in query_lower and nums:
        return f"The average is {sum(nums) / len(nums)}"

    if "sum" in query_lower or "add" in query_lower:
        if nums:
            return f"The sum is {sum(nums)}"

    if "maximum" in query_lower or "max" in query_lower:
        if nums:
            return f"The maximum number is {max(nums)}"

    if "minimum" in query_lower or "min" in query_lower:
        if nums:
            return f"The minimum number is {min(nums)}"

    if "sort" in query_lower and nums:
        return f"Sorted: {sorted(nums)}"

    return None

# ===== Message Processing =====

def process_message(user_input, on_response):
    """
    Process user input and call on_response(bot_msg) when the answer is ready.
    Code generation is async; all other responses are immediate.
    """
    user_input = user_input.strip()
    if not user_input:
        on_response("Please enter a message.")
        return

    record(f"You: {user_input}")

    # Step 1: Code requests — handled asynchronously
    if is_code_request(user_input):
        speak("Generating code, please wait.")
        def on_code_done(result):
            bot_msg = f"Bot (Code):\n{result}"
            record(bot_msg)
            on_response(bot_msg)
        generate_code_with_ollama(user_input, on_code_done)
        return

    # Step 2: Math
    math_response = handle_math_query(user_input)
    if math_response:
        bot_msg = f"Bot (Math): {math_response}"
        speak(math_response)
        record(bot_msg)
        on_response(bot_msg)
        return

    # Step 3: Wikipedia
    info_response = get_wikipedia_summary(user_input)
    bot_msg = f"Bot (Info): {info_response}"
    speak(info_response)
    record(bot_msg)
    on_response(bot_msg)

# ===== Tkinter GUI =====

class SmartBotGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🤖 SmartBot (Offline Code + Info + Voice)")
        self.root.geometry("700x520")
        self.root.minsize(500, 400)
        self.root.configure(bg="#2C2F33")

        self.chat_area = scrolledtext.ScrolledText(
            root, wrap=tk.WORD, bg="#23272A", fg="white",
            font=("Consolas", 11), padx=8, pady=6
        )
        self.chat_area.pack(padx=12, pady=12, fill=tk.BOTH, expand=True)
        self.chat_area.config(state=tk.DISABLED)

        bottom_frame = tk.Frame(root, bg="#2C2F33")
        bottom_frame.pack(fill=tk.X, padx=12, pady=(0, 12))

        self.user_input = tk.Entry(
            bottom_frame, font=("Consolas", 12), bg="#40444B", fg="white"
        )
        self.user_input.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.user_input.bind("<Return>", self.send_message)

        send_btn = tk.Button(
            bottom_frame, text="Send", command=self.send_message,
            bg="#7289DA", fg="white", font=("Consolas", 11, "bold"), width=10
        )
        send_btn.pack(side=tk.LEFT)

        controls_frame = tk.Frame(root, bg="#2C2F33")
        controls_frame.pack(fill=tk.X, padx=12)

        history_btn = tk.Button(
            controls_frame, text="Show History", command=self.show_history,
            bg="#99AAB5", fg="black", font=("Consolas", 10, "bold")
        )
        history_btn.pack(side=tk.LEFT, pady=(8, 0))

        clear_btn = tk.Button(
            controls_frame, text="Clear Chat", command=self.clear_chat,
            bg="#B0C4DE", fg="black", font=("Consolas", 10, "bold")
        )
        clear_btn.pack(side=tk.LEFT, padx=(8, 0), pady=(8, 0))

    def send_message(self, event=None):
        user_text = self.user_input.get().strip()
        if not user_text:
            return

        self.user_input.delete(0, tk.END)
        self.display_message(f"You: {user_text}")

        if user_text.lower() in ["exit", "quit"]:
            self.display_message("Bot: Goodbye!")
            speak("Goodbye!")
            self.root.after(1200, self._on_close)
            return

        # Show a "thinking" indicator for code requests
        if is_code_request(user_text):
            self.display_message("Bot (Code): ⏳ Generating, please wait...")

        process_message(user_text, self._on_bot_response)

    def _on_bot_response(self, message):
        """Thread-safe callback — schedule display on the main Tkinter thread."""
        self.root.after(0, self.display_message, message)

    def display_message(self, message):
        self.chat_area.config(state=tk.NORMAL)
        self.chat_area.insert(tk.END, message + "\n\n")
        self.chat_area.config(state=tk.DISABLED)
        self.chat_area.see(tk.END)

    def show_history(self):
        history_text = linked_list_history.display()
        hist_win = tk.Toplevel(self.root)
        hist_win.title("Chat History")
        hist_win.geometry("600x400")
        hist_area = scrolledtext.ScrolledText(hist_win, wrap=tk.WORD, font=("Consolas", 11))
        hist_area.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        hist_area.insert(tk.END, "---- Chat History ----\n\n" + history_text)
        hist_area.config(state=tk.DISABLED)

    def clear_chat(self):
        confirm = messagebox.askyesno(
            "Clear Chat",
            "Are you sure you want to clear the chat display?\nThis won't delete the history file."
        )
        if confirm:
            self.chat_area.config(state=tk.NORMAL)
            self.chat_area.delete("1.0", tk.END)
            self.chat_area.config(state=tk.DISABLED)

    def _on_close(self):
        _history_fh.close()
        self.root.destroy()

# ===== Entry Point =====

if __name__ == "__main__":
    root = tk.Tk()
    app = SmartBotGUI(root)
    root.protocol("WM_DELETE_WINDOW", app._on_close)  # clean up file handle on X button too
    root.mainloop()