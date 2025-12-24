SmartBot is a Python-based desktop chatbot application built using Tkinter.
It can answer general information questions, solve math problems, generate code offline, and speak responses using text-to-speech.

This project combines GUI development, data structures, file handling, multithreading, and AI integration into a single application.

: Features

1 Code Generation (Offline)
Generates programming code using Ollama + CodeLlama model.


2 Wikipedia Information Search
Fetches short and accurate summaries from Wikipedia.


3 Math Problem Solver
Supports:
Arithmetic expressions
Factorial
Power & square root
Average, sum, min, max, sorting


4 Voice Output
Speaks responses using Text-to-Speech.


5 Chat History Management
Stores chat history in a file
Uses Linked List for in-memory history
Uses Deque for efficient handling


6 User-Friendly GUI
Built with Tkinter
Scrollable chat area
Clear chat & show history options


7 Data Structures Used
Linked List – To store and display chat history
Deque (Queue) – For efficient message handling
File Handling – To save chat history permanently
This makes the project suitable for DSA-based academic evaluation.


8 Technologies & Libraries Used
Python 3
Tkinter (GUI)
Wikipedia API
Ollama (CodeLlama model)
pyttsx3 / gTTS (Text-to-Speech)
Multithreading
Regular Expressions
File Handling


: Project Structure
SmartBot/
│
├── main.py                # Main application code
├── chat_history.txt       # Stored chat history
├── requirements.txt       # Required libraries
└── README.md              # Project documentation


:How It Works

User enters a message
The bot checks:
Is it a code-related request?
Is it a math problem?
Otherwise, it searches Wikipedia
The response is:
Displayed in the GUI
Spoken using voice
Stored in chat history


:Notes

tkinter comes pre-installed with Python on most systems
Internet connection is required for:
Wikipedia
gTTS
Ollama must be installed for offline code generation

Code developed by Mehul Gupta
