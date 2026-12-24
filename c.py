
import socket
import json

HOST = "127.0.0.1"
PORT = 6000


def send(sock, data):
    msg = json.dumps(data, ensure_ascii=False) + "\n"
    sock.sendall(msg.encode("utf-8"))


name = input("請輸入玩家暱稱：")

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

try:
    client.connect((HOST, PORT))

    send(client, {"name": name})

    file = client.makefile("r", encoding="utf-8")

    for line in file:
        data = json.loads(line)

        if data["type"] == "info":
            print(data["message"])

        elif data["type"] == "start":
            print("\n" + data["message"])
            print("1. 剪刀")
            print("2. 石頭")
            print("3. 布")
            print("0. 離開遊戲")

            while True:
                choice = input("請輸入選項：")

                if choice in ["0", "1", "2", "3"]:
                    break

                print("選項錯誤，請重新輸入。")

            send(client, {"choice": choice})

            print("等待對手出拳...")

        elif data["type"] == "result":
            print("\n===== 對戰結果 =====")
            print("我方出拳：", data["my_choice"])
            print("對手出拳：", data["opponent_choice"])
            print("勝負結果：", data["winner"])
            print("===== 戰績統計 =====")
            print("勝場：", data["win"])
            print("敗場：", data["lose"])
            print("平手：", data["draw"])

        elif data["type"] == "end":
            print(data["message"])
            break

except ConnectionRefusedError:
    print("無法連線，請先啟動伺服器。")

except (OSError, ValueError) as e:
    print("連線異常：", e)

except KeyboardInterrupt:
    print("\n離開遊戲。")

finally:
    client.close()
