import socket 
import os 
import threading 
import time 
import tkinter as tk 
from tkinter import messagebox 


HEADER_SIZE = 10 
clients = []
player_scores = {}
questions = []
current_answers = []
# game/session flags
game_running = False 
server_socket = None 
questions_loaded = False 
disconnected_this_game = set()


def load_questions():
    global questions_loaded 
    # read file path from GUI and validate the format
    filepath = ent_filename.get().strip()
    if not filepath :
        messagebox.showerror("Error","Question file name is required.")
        return 
    resolved_path = filepath 
    if not os.path.isabs(resolved_path):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        alt_path = os.path.join(script_dir, resolved_path)
        if os.path.exists(alt_path):
            resolved_path = alt_path 
    if not os.path.exists(resolved_path):
        questions_loaded = False 
        lbl_file.config(text ="No file loaded")
        log(f"Could not open the file, not found.")
        return 

    try :
        with open(resolved_path, 'r', encoding ='utf-8', errors ='replace') as f :
            lines = [line.strip() for line in f.readlines() if line.strip()]


        if len(lines) % 5 != 0 :
            log(f"Could not open the file, Wrong Format!!")
            return 

        questions.clear()
        for i in range (0, len(lines), 5):
            q_text = lines[i]
            a_line = lines[i+1]
            b_line = lines[i+2]
            c_line = lines[i+3]
            ans_line = lines[i+4]
            if not (a_line.startswith("A - ")and b_line.startswith("B - ")and c_line.startswith("C - ")and ans_line.startswith("Answer: ")):
                log(f"Could not open the file, Wrong Format!")
                questions.clear()
                return 
            q = {
            'text':q_text,
            'A':a_line.split(" - ",1)[1],
            'B':b_line.split(" - ",1)[1],
            'C':c_line.split(" - ",1)[1],
            'correct':ans_line.split("Answer: ",1)[1].strip().upper()
            }
            questions.append(q)

        lbl_file.config(text = f"Loaded: {len(questions)} questions")
        log(f"File loaded successfully: {len(questions)} questions found.")
        questions_loaded = True 
    except Exception as e :
        questions_loaded = False 
        lbl_file.config(text ="No file loaded")
        log(f"Could not open the file, Wrong Format!!")


def start_server():
    global server_socket 
    # bind to the GUI port and listen for clients
    port = ent_port.get()
    if not port.isdigit():
        messagebox.showerror("Error","Port must be a number.")
        return 

    try :
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.bind(('0.0.0.0', int(port)))
        server_socket.listen(5)
        log(f"Server started on port {port}. Waiting for players...")


        btn_start_server.config(state = tk.DISABLED)
        ent_port.config(state = tk.DISABLED)

        threading.Thread(target = accept_clients, daemon = True).start()
    except Exception as e :
        log(f"Error starting server: {e}")

def accept_clients():
    while True :
        try :
            client_socket, addr = server_socket.accept()

            threading.Thread(target = handle_client_handshake, args = (client_socket, addr), daemon = True).start()
        except :
            break 

def handle_client_handshake(client_socket, addr):
    try :

        username = client_socket.recv(1024).decode('utf-8')

        if game_running :
            if username in disconnected_this_game :
                log(f"Rejected reconnect from {username} during game.")
            else :
                log(f"Rejected {username}: game already running.")
            client_socket.send("REJECT".encode('utf-8'))
            client_socket.close()
            return 


        for c in clients :
            if c['name']==username :
                log(f"Rejected {username}: username already taken.")
                client_socket.send("REJECT".encode ('utf-8'))
                client_socket.close()
                return 

        client_socket.send("ACCEPT".encode('utf-8'))

        # keep both live client list and total scores
        new_client = {'socket':client_socket, 'name':username, 'score':0, 'addr':addr}
        player_scores[username]=0 
        clients.append(new_client)
        log(f"Player connected: {username} from {addr}")


        threading.Thread(target = listen_to_client, args =(new_client ,),daemon = True ).start()

    except Exception as e :
        print(f"Handshake error: {e}")

def listen_to_client(client):
    while True :
        try :
            msg = client['socket'].recv(1024).decode('utf-8')
            if not msg :raise Exception ("Disconnected")

            if msg.startswith("ANSWER|"):
                ans = msg.split("|")[1]

                current_answers.append((client, ans))
                log(f"{client['name']} submitted an answer.")
        except :
            name = client['name']
            log(f"Player disconnected: {name}")
            if client in clients :
                player_scores[name] = client.get('score', player_scores.get(name, 0))
                clients.remove(client)
                client['socket'].close()
            if game_running :
                disconnected_this_game.add(name)

            if game_running and clients :
                broadcast(f"MSG|Player {name} disconnected.")

            break 


def start_game():
    global game_running 
    # validate inputs before starting the game loop
    num_q_str = ent_num_questions.get().strip()
    if not num_q_str :
        messagebox.showerror("Error","Number of questions is required.")
        log("Error: Number of questions is required.")
        return 
    if not num_q_str.isdigit()or int(num_q_str )<=0 :
        messagebox.showerror("Error","Number of questions must be a positive integer.")
        log("Error: Number of questions must be a positive integer.")
        return 
    num_q = int(num_q_str)

    if not questions_loaded or not questions :
        messagebox.showwarning("Warning","No questions file loaded successfully.")
        log("Warning: No questions file loaded successfully.")
        return 

    disconnected_this_game.clear()
    player_scores.clear()
    for c in clients :
        c['score']=0 
        player_scores[c['name']]=0 

    if len(clients )<2 :
        messagebox.showwarning("Warning","Need at least 2 players to start.")
        return 

    game_running = True 
    btn_start_game.config(state = tk.DISABLED)
    threading.Thread(target = game_loop, daemon = True).start()

def game_loop():
    global game_running 
    num_q = int(ent_num_questions.get())
    # send initial scoreboard once game starts
    log("GAME STARTED")
    sb_text = build_scoreboard_text()
    broadcast(f"MSG|{sb_text}")
    log(sb_text)


    for i in range (num_q):
        if len(clients)==0 :
            broadcast("MSG|Game Over: No players remaining.")
            break 

        end_after_round = len(clients)<2 
        q = questions[i %len(questions)]
        current_answers.clear()


        q_str = f"Q|{q['text']}|{q['A']}|{q['B']}|{q['C']}"
        broadcast(q_str)
        log(f"Asking: {q['text']}")

        while True :
            # wait until all connected players answer (or everyone leaves)
            if len(clients)==0 :
                break 
            if len(clients)<2 :
                end_after_round = True 
            if len(current_answers )>=len(clients):
                break 
            time.sleep(0.1)


        first_correct_found = False 
        round_log = f"\n--- Round {i+1} Results ---\nCorrect Answer: {q['correct']}\n"

        for (client, ans )in current_answers :
            earned = 0 
            status ="Incorrect"
            if ans == q['correct']:
                status = "Correct"
                earned = 1 

                if not first_correct_found :
                    earned += (len(clients)-1)
                    first_correct_found = True 
                    status += " (Fastest! Bonus applied)"
            else :
                status += f" (Correct answer: {q['correct']})"

            client['score']+=earned 

            try :
                client['socket'].send(f"MSG|Result: {status}. You got {earned} pts.".encode('utf-8'))
            except :pass 


        for client in clients :
            player_scores[client['name']]=client['score']
        sb_text = build_scoreboard_text()
        broadcast(f"MSG|{sb_text}")
        log(sb_text)
        time.sleep(2)
        if end_after_round :
            winner_text = build_winner_text()
            if winner_text :
                broadcast(f"MSG|{winner_text}")
                log(winner_text )
            broadcast("MSG| GAME OVER ")
            close_all_clients()
            game_running = False 
            disconnected_this_game.clear()
            log("Game finished.")
            btn_start_game.config(state = tk.NORMAL)
            return 


    winner_text = build_winner_text()
    if winner_text :
        broadcast(f"MSG|{winner_text}")
        log(winner_text)
    broadcast("MSG| GAME OVER ")
    close_all_clients()
    game_running = False 
    disconnected_this_game.clear()
    log("Game finished.")
    btn_start_game.config(state = tk.NORMAL)



def broadcast(msg):
    for c in clients :
        try :
            c['socket'].send(msg.encode('utf-8'))
        except :
            pass 

def close_all_clients():
    for c in clients :
        try :
            c['socket'].close()
        except :
            pass 
    clients.clear()

def build_scoreboard_text():

    connected_names = {c['name']for c in clients}
    entries = []
    for name, score in player_scores.items():
        entries.append((name, score, name in connected_names))


    entries.sort(key = lambda t :(-t[1], t[0]))

    sb_text ="SCOREBOARD:\n"
    rank = 1 
    prev_score = None 
    for idx, (name, score, is_connected)in enumerate(entries):
        if idx >0 and score <prev_score :
            rank = idx+1 
        status =""if is_connected else " (disconnected)"
        sb_text +=f"{rank}. {name} : {score} pts{status}\n"
        prev_score = score 
    return sb_text 

def build_winner_text():
    if not player_scores :
        return ""
    max_score = max(player_scores.values())
    winners = [name for name, score in player_scores.items()if score == max_score]
    if len(winners)==1 :
        return f"Winner: {winners[0]} with {max_score} pts"
    return f"Winners: {', '.join(winners)} with {max_score} pts"

def log(msg):
    for line in str (msg).splitlines():
        listbox_log.insert(tk.END, line )
    listbox_log.yview(tk.END)

def on_close():
    global game_running 
    if game_running :
        broadcast("MSG| GAME OVER ")
        log("Game ended by server shutdown.")
        game_running = False 
    close_all_clients()
    if server_socket :
        try :
            server_socket.close()
        except :
            pass 
    root.destroy()

root = tk.Tk()
root.title("Quiz Server")
root.protocol("WM_DELETE_WINDOW", on_close )

frame_top = tk.Frame(root)
frame_top.pack(pady = 5)

tk.Label(frame_top, text ="Port:").pack(side = tk.LEFT)
ent_port = tk.Entry(frame_top, width =10)
ent_port.pack(side = tk.LEFT, padx = 5)
btn_start_server = tk.Button(frame_top, text ="Start Server", command = start_server)
btn_start_server.pack(side = tk.LEFT)

frame_file = tk.Frame(root)
frame_file.pack(pady = 5)
tk.Label(frame_file, text ="Question File:").pack(side = tk.LEFT)
ent_filename = tk.Entry(frame_file, width = 25)
ent_filename.pack(side = tk.LEFT, padx = 5)
btn_load = tk.Button(frame_file, text ="Load Questions File", command = load_questions)
btn_load.pack(side = tk.LEFT)
lbl_file = tk.Label(frame_file, text ="No file loaded")
lbl_file.pack(side = tk.LEFT, padx = 10)

frame_game = tk.Frame(root)
frame_game.pack(pady = 5)
tk.Label(frame_game, text ="Num Questions:").pack(side = tk.LEFT)
ent_num_questions = tk.Entry(frame_game, width = 5)
ent_num_questions.pack(side = tk.LEFT, padx = 5)
btn_start_game = tk.Button(frame_game, text ="Start Game", command = start_game)
btn_start_game.pack(side = tk.LEFT)

listbox_log = tk.Listbox(root, width = 60, height = 15)
listbox_log.pack(padx = 10, pady = 10)

root.mainloop()
