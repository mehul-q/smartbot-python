import tkinter as tk
from tkinter import scrolledtext, messagebox
import wikipedia
from wikipedia import DisambiguationError, PageError
from collections import deque
import re
import os
import subprocess
import math
import pyttsx3
from gtts import gTTS
from playsound import playsound
import tempfile
import threading
import os
# ===== Initialize voice engine =====
engine = pyttsx3.init()
engine.setProperty("rate", 170)
engine.setProperty("voice", engine.getProperty("voices")[0].id)

# ===== Linked List for Chat History =====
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
queue_history = deque()
linked_list_history = ChatHistoryLinkedList()
history_file = "chat_history.txt"

if not os.path.exists(history_file):
    open(history_file, "a", encoding="utf-8").close()

# ===== Utility =====
def speak(text):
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
    with open(history_file, "a", encoding="utf-8") as file:
        file.write(message + "\n")

def generate_code_with_ollama(task_desc):
    try:
        result = subprocess.run(
            ["ollama", "run", "codellama"],
            input=task_desc.encode(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        return result.stdout.decode().strip()
    except FileNotFoundError:
        return "⚠️ Ollama not found — please install it from https://ollama.com/download."
    except Exception as e:
        return f"⚠️ Error while generating code: {e}"

def is_code_request(text):
    text_lower = text.lower()
    return bool(re.search(r'\b(write|code|program|function|script|algorithm|make|generate|create|implement)\b', text_lower))

# ===== Wikipedia helper =====
def clean_query(text):
    text = text.lower().strip()
    text = re.sub(
        r'^(who|what|where|when|why|how|tell me about|define|explain|describe|give me information on|write about|give details on|say something about)\s+',
        '',
        text
    )
    text = re.sub(r'\?$', '', text)
    return text.strip()

def get_wikipedia_summary(query):
    query = query.strip()
    if not query:
        return "Please enter a search term."

    query = clean_query(query)
    query = query.rstrip("?.! ")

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
    query = query.lower().strip()

    try:
        if re.match(r'^[\d\s\+\-\*\/\(\)\.]+$', query.replace(" ", "")):
            result = eval(query)
            return f"The result is {result}"
    except:
        pass

    numbers = re.findall(r'-?\d+(?:\.\d+)?', query)
    nums = [float(n) for n in numbers] if numbers else []

    if "factorial" in query:
        n = int(nums[0]) if nums else 0
        return f"The factorial of {n} is {math.factorial(n)}"

    if "power" in query or "raised" in query or "^" in query:
        if len(nums) >= 2:
            return f"{nums[0]} raised to {nums[1]} is {nums[0] ** nums[1]}"

    if "square root" in query or "sqrt" in query:
        if nums:
            return f"The square root of {nums[0]} is {math.sqrt(nums[0])}"

    if "average" in query and nums:
        return f"The average is {sum(nums)/len(nums)}"

    if "sum" in query or "add" in query:
        return f"The sum of the array is {sum(nums)}"

    if "maximum" in query or "max" in query:
        return f"The maximum number is {max(nums)}"

    if "minimum" in query or "min" in query:
        return f"The minimum number is {min(nums)}"

    if "sort" in query:
        return f"Sorted array: {sorted(nums)}"

    return None

# ===== Message Processing =====
def process_message(user_input):
    user_input = user_input.strip()
    if not user_input:
        return "Please enter a message."

    user_msg = f"You: {user_input}"
    append_message_to_file(user_msg)
    linked_list_history.append(user_msg)

    # ✅ Step 1: Code Queries (priority)
    if is_code_request(user_input):
        speak("Here is the answer.")
        bot_response = generate_code_with_ollama(user_input)
        bot_msg = f"Bot (Code):\n{bot_response}"
        linked_list_history.append(bot_msg)
        append_message_to_file(bot_msg)
        return bot_msg

    # ✅ Step 2: Math Queries
    math_response = handle_math_query(user_input)
    if math_response:
        bot_msg = f"Bot (Math): {math_response}"
        speak(math_response)
        linked_list_history.append(bot_msg)
        append_message_to_file(bot_msg)
        return bot_msg

    # ✅ Step 3: Wikipedia Queries
    info_response = get_wikipedia_summary(user_input)
    bot_msg = f"Bot (Info): {info_response}"
    speak(info_response)
    linked_list_history.append(bot_msg)
    append_message_to_file(bot_msg)
    return bot_msg

# ===== Tkinter GUI =====
class SmartBotGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🤖 SmartBot (Offline Code + Info + Voice)")
        self.root.geometry("700x520")
        self.root.minsize(500, 400)
        self.root.configure(bg="#2C2F33")

        self.chat_area = scrolledtext.ScrolledText(
            root, wrap=tk.WORD, bg="#23272A", fg="white", font=("Consolas", 11), padx=8, pady=6
        )
        self.chat_area.pack(padx=12, pady=12, fill=tk.BOTH, expand=True)
        self.chat_area.config(state=tk.DISABLED)

        bottom_frame = tk.Frame(root, bg="#2C2F33")
        bottom_frame.pack(fill=tk.X, padx=12, pady=(0, 12))

        self.user_input = tk.Entry(bottom_frame, font=("Consolas", 12), bg="#40444B", fg="white")
        self.user_input.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.user_input.bind("<Return>", self.send_message)

        send_btn = tk.Button(bottom_frame, text="Send", command=self.send_message, bg="#7289DA", fg="white",
                             font=("Consolas", 11, "bold"), width=10)
        send_btn.pack(side=tk.LEFT)

        controls_frame = tk.Frame(root, bg="#2C2F33")
        controls_frame.pack(fill=tk.X, padx=12)

        history_btn = tk.Button(controls_frame, text="Show History", command=self.show_history,
                                bg="#99AAB5", fg="black", font=("Consolas", 10, "bold"))
        history_btn.pack(side=tk.LEFT, pady=(8, 0))

        clear_btn = tk.Button(controls_frame, text="Clear Chat", command=self.clear_chat,
                              bg="#B0C4DE", fg="black", font=("Consolas", 10, "bold"))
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
            self.root.after(1200, self.root.destroy)
            return

        response = process_message(user_text)
        self.display_message(response)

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
        confirm = messagebox.askyesno("Clear Chat", "Are you sure you want to clear the chat display? This won't delete the history file.")
        if confirm:
            self.chat_area.config(state=tk.NORMAL)
            self.chat_area.delete("1.0", tk.END)
            self.chat_area.config(state=tk.DISABLED)

# ===== Entry Point =====
if __name__ == "__main__":
    root = tk.Tk()
    app = SmartBotGUI(root)
    root.mainloop()
