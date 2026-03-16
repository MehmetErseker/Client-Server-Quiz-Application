# Client-Server Quiz Application

A simple Python socket quiz game with two GUI apps:
- `server.py`: hosts the game and controls rounds
- `client.py`: lets players join and answer questions

## Requirements
- Python 3
- Tkinter (usually included with Python)

## Files
- `server.py`
- `client.py`
- `quiz_qa.txt` (sample question file)

## Run
1. Start the server:
   ```bash
   python server.py
   ```
2. In the server window:
   - Enter a port and click **Start Server**
   - Enter question file name (for example `quiz_qa.txt`) and click **Load Questions File**
   - Enter number of questions and click **Start Game**
3. Start one or more clients:
   ```bash
   python client.py
   ```
4. In each client window:
   - Enter server IP, port, and a unique player name
   - Click **Connect**
   - Select `A`, `B`, or `C` and click **Submit Answer**

Note: At least 2 connected players are required to start a game.

## Question File Format
Each question must use exactly 5 lines:
1. Question text
2. `A - option text`
3. `B - option text`
4. `C - option text`
5. `Answer: A` (or `B` / `C`)

Repeat this 5-line block for all questions.
