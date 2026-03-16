import socket 
import threading 
import tkinter as tk 
from tkinter import messagebox 

client_socket = None 
username = ""
# simple flags to keep UI behavior consistent
rejoin_blocked = False 
local_disconnect = False 


def connect_to_server():
    global client_socket ,username 
    # block reconnects after a drop during the same game
    if rejoin_blocked :
        messagebox.showerror("Error","You were disconnected from the game and cannot rejoin.")
        return 
    ip = ent_ip.get()
    port = ent_port.get()
    username = ent_name.get()

    if not ip or not port or not username :
        messagebox.showerror("Error","All fields required")
        log("Error: All fields required.")
        return 

    try :
        # open socket and send name as handshake
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM )
        client_socket.connect((ip, int(port)))


        client_socket.send(username.encode('utf-8'))


        response = client_socket.recv(1024).decode('utf-8')
        if response == "REJECT":
            client_socket.close()
            log("Error: Unable to connect to the server")
            return 

        log("Connected to server successfully.")


        btn_connect.config(state = tk.DISABLED)
        ent_ip.config (state = tk.DISABLED)
        ent_port.config(state = tk.DISABLED)
        ent_name.config(state = tk.DISABLED)
        btn_disc.config(state = tk.NORMAL)

        threading.Thread(target = listen_to_server, daemon = True).start()

    except Exception as e :
        messagebox.showerror("Connection Error", str(e))
        log (f"Connection Error: {e}")

def listen_to_server ():
    global local_disconnect 
    while True :
        try :
            msg = client_socket.recv(4096).decode('utf-8')
            if not msg :
                if not local_disconnect :
                    log("Server closed the connection.")
                    root.after(0, mark_disconnected)
                break 


            if msg.startswith("Q|"):
                parts = msg.split("|")
                question_text = parts[1]
                update_ui_question(question_text, parts[2], parts[3], parts[4])

            elif msg.startswith("MSG|"):
                text = msg[4:]
                log(text)

        except :
            if not local_disconnect :
                log("Connection lost.")
                root.after(0, mark_disconnected)
            break 
    if local_disconnect :
        local_disconnect = False 

def send_answer():
    choice = var_choice.get()
    if not choice :return 

    try :
        # send a single letter answer A,B,C
        client_socket.send(f"ANSWER|{choice}".encode('utf-8'))
        log(f"Submitted answer: {choice}")
        btn_submit.config(state = tk.DISABLED)
    except :
        log("Error sending answer.")

def disconnect():
    global local_disconnect 
    local_disconnect = True 
    if client_socket :
        try :
            client_socket.close()
        except :
            pass 
    mark_disconnected()

def mark_disconnected():
    global rejoin_blocked, client_socket 
    # keep the window open but lock the controls
    rejoin_blocked = False 
    client_socket = None 
    ent_ip.config(state = tk.NORMAL)
    ent_port.config(state = tk.NORMAL)
    ent_name.config(state = tk.NORMAL)
    btn_connect.config(state = tk.NORMAL)
    btn_submit.config(state = tk.DISABLED)
    btn_disc.config(state = tk.DISABLED)
    log("You have been disconnected.")


def update_ui_question(q_text, a, b, c):
    lbl_question.config(text = q_text)
    rb_a.config(text =f"A: {a}",state = tk.NORMAL)
    rb_b.config(text =f"B: {b}",state = tk.NORMAL)
    rb_c.config(text =f"C: {c}",state = tk.NORMAL)
    btn_submit.config(state = tk.NORMAL)
    var_choice.set(None)

def log(msg):
    for line in str (msg).splitlines():
        listbox_log.insert(tk.END, line)
    listbox_log.yview(tk.END)


root = tk.Tk()
root.title("Quiz Client")

frame_conn = tk.Frame(root)
frame_conn.pack(pady = 5)

tk.Label(frame_conn, text ="IP:").grid(row = 0, column = 0)
ent_ip = tk.Entry(frame_conn, width = 15)
ent_ip.grid(row =0, column = 1)

tk.Label(frame_conn, text ="Port:").grid(row = 0, column = 2)
ent_port = tk.Entry(frame_conn, width = 8)
ent_port.grid(row = 0, column = 3)

tk.Label(frame_conn, text ="Name:").grid(row = 1, column = 0)
ent_name = tk.Entry(frame_conn, width = 15)
ent_name.grid(row = 1, column = 1)

btn_connect = tk.Button(frame_conn, text ="Connect", command = connect_to_server)
btn_connect.grid(row = 1, column = 2, columnspan = 2, pady = 5)


frame_q = tk.LabelFrame(root, text ="Current Question", padx = 10, pady = 10)
frame_q.pack(fill ="both", expand ="yes", padx = 10)

lbl_question = tk.Label(frame_q, text ="Waiting for game to start...", wraplength = 300)
lbl_question.pack(pady = 5)

var_choice = tk.StringVar()
rb_a = tk.Radiobutton(frame_q, text ="A", variable = var_choice, value ="A", state = tk.DISABLED)
rb_a.pack(anchor ="w")
rb_b = tk.Radiobutton(frame_q, text ="B", variable = var_choice, value ="B", state = tk.DISABLED)
rb_b.pack(anchor ="w")
rb_c = tk.Radiobutton(frame_q, text ="C", variable = var_choice, value ="C", state = tk.DISABLED)
rb_c.pack(anchor ="w")

btn_submit = tk.Button(frame_q, text ="Submit Answer", command = send_answer, state = tk.DISABLED)
btn_submit.pack(pady = 5)


listbox_log = tk.Listbox(root, width = 50, height = 10)
listbox_log.pack(padx = 10, pady = 10)

btn_disc = tk.Button(root, text ="Disconnect", command = disconnect, bg ="red", fg ="white")
btn_disc.pack(pady = 5)

root.mainloop()
