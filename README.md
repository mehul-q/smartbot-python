# 🤖 SmartBot — Python Desktop Chatbot

SmartBot is a Python-based desktop chatbot application with a Tkinter GUI. It combines offline AI-powered code generation, Wikipedia-based information lookup, safe math problem solving, and text-to-speech output — all without freezing the UI. The project also demonstrates core Data Structures & Algorithms (DSA) concepts including Linked Lists, Deques, and File Handling.

---

## ✨ Features

### 1. 💻 Code Generation (Async, Offline)
Generate programming code offline using [Ollama](https://ollama.com/) with the **CodeLlama** model. Just ask in natural language — e.g., *"Write a Python function to sort a list"* — and SmartBot will produce the code.

Code generation runs in a **background thread** with a 2-minute timeout, so the UI stays fully responsive while Ollama works. A `⏳ Generating, please wait...` indicator appears immediately in the chat.

### 2. 🔍 Wikipedia Information Search
Fetches concise, accurate summaries from Wikipedia for general knowledge questions. Handles disambiguation and partial matches gracefully.

### 3. 🧮 Math Problem Solver (Secure)
Supports a wide range of mathematical operations using a **safe AST-based evaluator** — no `eval()`:
- Basic arithmetic expressions (e.g., `12 * (3 + 4)`)
- Factorial, power, square root
- Average, sum, min, max, and sorting of number sets

### 4. 🔊 Voice Output (Text-to-Speech)
SmartBot speaks every response aloud using **gTTS** (Google Text-to-Speech). Speech runs on a dedicated background thread so the UI never blocks.

### 5. 📝 Chat History Management
- Conversations are saved permanently to `chat_history.txt`
- The history file is opened **once** at startup and flushed after every message (no repeated open/close overhead)
- A **Linked List** and a **Deque** both store the in-memory session history via the unified `record()` helper
- View the full history in a dedicated popup window at any time
- File handle is safely closed on window exit (both the `exit` command and the ✕ button)

### 6. 🖥️ User-Friendly GUI
- Built with **Tkinter** — no browser needed
- Dark-themed, scrollable chat area
- "Send" button and `Enter` key support
- "Show History" and "Clear Chat" controls
- Bot responses from background threads are safely posted back to the main thread via `root.after()`

---

## 🗂️ Project Structure

```
smartbot-python/
│
├── smartbot.py          # Main application — GUI + all bot logic
├── chat_history.txt     # Persistent chat log (auto-created on first run)
├── requirements.txt     # Third-party Python dependencies
└── README.md            # Project documentation
```

---

## 🧠 Data Structures Used

| Structure | Purpose |
|-----------|---------|
| **Linked List** | In-memory storage and traversal of chat history |
| **Deque (Queue)** | Mirrors every message append alongside the Linked List |
| **File Handling** | Persistent storage of chat history across sessions |

The unified `record()` helper writes to all three stores in one call, keeping them in sync at all times. These make SmartBot suitable for **DSA-based academic evaluation**.

---

## 🛠️ Technologies & Libraries

| Library / Tool | Role |
|----------------|------|
| Python 3 | Core language |
| Tkinter | GUI framework (built-in) |
| `wikipedia` | Wikipedia search & summaries |
| `gTTS` | Google-powered TTS (sole TTS engine) |
| `playsound` | Audio playback for gTTS output |
| Ollama + CodeLlama | Offline AI code generation |
| `threading` | Non-blocking TTS and code generation |
| `ast`, `operator` | Safe arithmetic expression evaluation |
| `re`, `math` | Regex parsing and math operations |
| `subprocess` | Invoking the Ollama CLI |
| `collections.deque` | Efficient message queue (DSA component) |
| `tempfile`, `os` | Temp file management for TTS audio |

> **Note:** `pyttsx3` has been removed — it was previously initialized but never actually called. `gTTS` handles all voice output.

---

## ⚙️ Installation & Setup

### Prerequisites
- **Python 3.8+**
- **Internet connection** (for Wikipedia and gTTS)
- **Ollama** installed for offline code generation → [Download here](https://ollama.com/download)

### 1. Clone the Repository
```bash
git clone https://github.com/mehul-q/smartbot-python.git
cd smartbot-python
```

### 2. Install Python Dependencies
```bash
pip install -r requirements.txt
```

> **Note:** `tkinter`, `threading`, `math`, `ast`, `operator`, `os`, `re`, `subprocess`, `collections`, and `tempfile` are part of the Python standard library and do **not** need to be installed separately.
>
> **Linux users** may need to install Tkinter explicitly:
> ```bash
> sudo apt-get install python3-tk
> ```

### 3. Pull the CodeLlama Model (for code generation)
```bash
ollama pull codellama
```
> Skip this step if you don't need offline code generation. SmartBot will show a clear warning message instead of crashing.

### 4. Run the Application
```bash
python smartbot.py
```

---

## 🚀 How It Works

When a user sends a message, SmartBot processes it through a priority chain:

```
User Input
    │
    ▼
Is it a code request?  ──Yes──▶  Background Thread → Ollama/CodeLlama  ──▶  Response (async)
    │ No
    ▼
Is it a math problem?  ──Yes──▶  Safe AST Math Engine                  ──▶  Response
    │ No
    ▼
Wikipedia Search                                                         ──▶  Response
```

Every response is:
- Displayed in the chat window (thread-safe via `root.after()`)
- Spoken aloud via gTTS (background thread)
- Saved to `chat_history.txt`, the Linked List, and the Deque via `record()`

---

## 🔒 Security

The original code used Python's `eval()` to handle arithmetic, which allowed arbitrary code execution. This version replaces it with a **whitelist-based AST evaluator** (`_safe_eval`) that only permits numeric literals and the operators `+`, `-`, `*`, `/`, and `**`. Any other input is rejected before execution.

---

## 💬 Example Queries

| Input | SmartBot Behaviour |
|-------|--------------------|
| `Write a Python function to reverse a string` | Async code generation via CodeLlama |
| `What is quantum computing?` | Wikipedia summary |
| `12 * (3 + 4)` | Safe AST eval → `84` |
| `What is the factorial of 7?` | Math engine → `5040` |
| `Average of 10 20 30 40` | Math engine → `25.0` |
| `Square root of 144` | Math engine → `12.0` |
| `exit` / `quit` | Graceful goodbye + file handle close + window exit |

---

## 📋 Requirements

```
wikipedia
gTTS
playsound==1.2.2
```

Install with:
```bash
pip install -r requirements.txt
```

> `pyttsx3` is **no longer required** and can be removed from `requirements.txt` if present.

---

## ⚠️ Notes & Known Limitations

- **gTTS requires internet** — if offline, voice output will silently fail (error printed to console).
- **Ollama must be installed and running** locally for code generation to work. If not found, SmartBot shows a clear error message. If the model takes longer than 2 minutes, generation times out gracefully.
- **`playsound` version is pinned** to `1.2.2` due to compatibility issues in newer versions.
- The chat history file (`chat_history.txt`) grows indefinitely — clear it manually if needed.

---

## 👨‍💻 Author

**Mehul Gupta**  
GitHub: [@mehul-q](https://github.com/mehul-q)

---

## 📄 License

This project is open source. Feel free to fork, modify, and use it for learning or academic purposes.