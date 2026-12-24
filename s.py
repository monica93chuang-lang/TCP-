
import socket
import threading
import queue
import json
import logging

HOST = "0.0.0.0"
PORT = 6000

choices = {"1": "剪刀", "2": "石頭", "3": "布"}
players = []
messages = queue.Queue()

logging.basicConfig(
    filename="game.log",
    level=logging.INFO,
    encoding="utf-8",
    format="%(asctime)s - %(message)s"
)


# 傳送 JSON 訊息
def send(sock, data):
    msg = json.dumps(data, ensure_ascii=False) + "\n"
    sock.sendall(msg.encode("utf-8"))


# 廣播訊息
def broadcast(data):
    for player in players:
        try:
            send(player["socket"], data)
        except OSError:
            pass


# 接收玩家訊息
def receive(player_id, file):
    try:
        for line in file:
            data = json.loads(line)
            messages.put((player_id, data.get("choice")))
    except (OSError, ValueError):
        pass
    finally:
        messages.put((player_id, None))


# 判斷勝負
def judge(a, b):
    if a == b:
        return 0

    if (a, b) in [("1", "3"), ("2", "1"), ("3", "2")]:
        return 1

    return 2


server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen(2)

print("猜拳伺服器已啟動，等待兩位玩家連線...")

try:
    # 等待兩位玩家
    for i in range(2):
        conn, addr = server.accept()
        file = conn.makefile("r", encoding="utf-8")
        data = json.loads(file.readline())

        player = {
            "socket": conn,
            "file": file,
            "name": data["name"],
            "win": 0,
            "lose": 0,
            "draw": 0
        }

        players.append(player)
        print(f"玩家 {player['name']} 已連線：{addr}")

        threading.Thread(
            target=receive,
            args=(i, file),
            daemon=True
        ).start()

        send(conn, {
            "type": "info",
            "message": "連線成功，等待遊戲開始。"
        })

    round_number = 0
    running = True

    while running:
        round_number += 1
        answers = {}

        broadcast({
            "type": "start",
            "message": f"第 {round_number} 局開始！"
        })

        # 等待兩位玩家出拳
        while len(answers) < 2:
            player_id, choice = messages.get()

            if choice is None or choice == "0":
                broadcast({
                    "type": "end",
                    "message": "有玩家離開，遊戲結束。"
                })
                running = False
                break

            if choice not in choices:
                send(players[player_id]["socket"], {
                    "type": "start",
                    "message": "輸入錯誤，請重新輸入。"
                })
                continue

            if player_id not in answers:
                answers[player_id] = choice

        if not running:
            break

        # 判斷勝負
        result = judge(answers[0], answers[1])

        if result == 0:
            players[0]["draw"] += 1
            players[1]["draw"] += 1
            winner = "平手"
        else:
            players[result - 1]["win"] += 1
            players[2 - result]["lose"] += 1
            winner = players[result - 1]["name"] + " 獲勝"

        record = (
            f"第 {round_number} 局："
            f"{players[0]['name']} 出 {choices[answers[0]]}，"
            f"{players[1]['name']} 出 {choices[answers[1]]}，"
            f"結果：{winner}"
        )

        print(record)
        logging.info(record)

        # 傳送個人結果及統計
        for i, player in enumerate(players):
            send(player["socket"], {
                "type": "result",
                "my_choice": choices[answers[i]],
                "opponent_choice": choices[answers[1 - i]],
                "winner": winner,
                "win": player["win"],
                "lose": player["lose"],
                "draw": player["draw"]
            })

except (OSError, ValueError, KeyError) as e:
    print("連線異常：", e)

except KeyboardInterrupt:
    print("伺服器停止。")

finally:
    for player in players:
        try:
            player["socket"].shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

        player["socket"].close()

    server.close()
