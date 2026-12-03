import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from ultralytics import YOLO
import cv2, csv, json, os, random, time, logging, requests, threading, pyttsx3
import numpy as np
from datetime import datetime

# --- SETTINGS & CONSTANTS ---
ZONE_FILE = "zones.json"
CSV_FILE = "crowd_analytics.csv"
LOG_FILE = "system_log.txt"
max_people_limit = 5
line_x = 640
line_y = 380
max_dwell_time = 10
csv_save_interval = 2.0
alert_cooldown = 10.0
voice_cooldown = 10.0

TELEGRAM_BOT_TOKEN = "9224878044:AAGkzCpye1OW8TrWOzRlYVy6VWWZvsh-vdc"
TELEGRAM_CHAT_ID = "7780548127"

for folder in ["alerts", "logs"]:
    os.makedirs(folder, exist_ok=True)

logging.basicConfig(filename=os.path.join("logs", LOG_FILE), level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

def speak_alert(message):
    global is_speaking
    if is_speaking:
        return  # अगर पहले से बोल रहा है, तो नया वाक्य शुरू न करे
    def _speak():
        global is_speaking
        is_speaking = True
        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', 160)
            engine.say(message)
            engine.runAndWait()
        except Exception as e:
            logging.error(f"Voice Alert Error: {e}")
        finally:
            is_speaking = False  # बोलना खत्म होते ही लॉक खोल दे
    threading.Thread(target=_speak, daemon=True).start()


def send_telegram_alert(image_path, alert_title, people_count):
    if TELEGRAM_BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        return
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto"
        caption = f"🚨 *{alert_title}* 🚨\n👥 Live People: {people_count}\n⏰ Time: {datetime.now().strftime('%H:%M:%S')}"
        with open(image_path, "rb") as photo:
            requests.post(url, data={"chat_id": TELEGRAM_CHAT_ID, "caption": caption, "parse_mode": "Markdown"}, files={"photo": photo}, timeout=5)
        logging.info(f"Telegram alert sent: {alert_title}")
    except Exception as e:
        logging.error(f"Telegram Alert Failed: {e}")

# --- Time setup ---
def format_time(seconds):
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h}h {m}m {s}s"
    elif m > 0:
        return f"{m}m {s}s"
    return f"{s}s"


# --- GLOBAL VARIABLES ---
zones, drawing, start_point, current_mouse_pos, fullscreen = [], False, None, None, False
heatmap_accumulator = None
show_heatmap = False
is_speaking = False  # यह सुनिश्चित करेगा कि एक वाक्य पूरा होने के बाद ही दूसरा बोले
previous_positions, person_entry_times = {}, {}
counted_entry_ids, counted_exit_ids = set(), set()
entry_count, exit_count = 0, 0
last_csv_time, last_alert_time, last_voice_time = time.time(), 0, 0

def save_zones():
    with open(ZONE_FILE, "w") as f:
        json.dump(zones, f, indent=4)

def load_zones():
    if os.path.exists(ZONE_FILE):
        with open(ZONE_FILE, "r") as f:
            return json.load(f)
    return []

def draw_zone_callback(event, x, y, flags, param):
    global drawing, start_point, current_mouse_pos, zones
    if event == cv2.EVENT_LBUTTONDOWN:
        drawing, start_point, current_mouse_pos = True, (x, y), (x, y)
    elif event == cv2.EVENT_MOUSEMOVE and drawing:
        current_mouse_pos = (x, y)
    elif event == cv2.EVENT_LBUTTONUP:
        drawing, current_mouse_pos = False, None
        sx, sy = start_point
        if abs(sx - x) > 10 and abs(sy - y) > 10:
            zones.append({"start": [sx, sy], "end": [x, y], "color": [random.randint(50, 255) for _ in range(3)], "label": f"Zone {len(zones) + 1}", "live_count": 0})
            save_zones()

# --- INITIALIZATION ---
model = YOLO("yolov8n.pt")
cap = cv2.VideoCapture("crowd.mp4") 
if not cap.isOpened():
    print("Critical Error: Could not open video source.")
    exit()

zones = load_zones()
cv2.namedWindow("AI Crowd Monitoring System", cv2.WINDOW_NORMAL)
cv2.setMouseCallback("AI Crowd Monitoring System", draw_zone_callback)

if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, "w", newline="") as f:
        csv.writer(f).writerow(["Timestamp", "Total_Live_People", "Entry_Count", "Exit_Count", "Max_Dwell_Sec", "Active_Zone_Metrics"])

# --- MAIN LOOP ---
while True:
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        continue

    height, width = frame.shape[:2]
    line_x = int(width / 2)

    total_people_live, max_current_dwell = 0, 0
    fall_detected_in_frame = False

    if heatmap_accumulator is None:
        heatmap_accumulator = np.zeros((height, width), dtype=np.float32)
    # heatmap_accumulator *= 0.92       #######
    heatmap_accumulator *= 0.95   

    for z in zones:
        z["live_count"] = 0

    results = model.track(frame, persist=True, classes=0, conf=0.5, tracker="bytetrack.yaml", verbose=False)  ### 0.35

    for r in results:
        boxes = r.boxes
        if boxes.id is not None:
            ids = boxes.id.cpu().numpy().astype(int)
            xyxy = boxes.xyxy.cpu().numpy()
            total_people_live = len(ids)

            for box, id in zip(xyxy, ids):
                x1, y1, x2, y2 = box
                # cx, cy = int((x1 + x2) / 2), int((y1 + y2) / 2)  ######
                cx, cy = int((x1 + x2) / 2), int((y2))

                box_w, box_h = (x2 - x1), (y2 - y1)

                if id not in person_entry_times:
                    person_entry_times[id] = time.time()
                dwell_time = int(time.time() - person_entry_times[id])
                max_current_dwell = max(max_current_dwell, dwell_time)

                if box_w > (box_h * 1.5):
                    fall_detected_in_frame = True
                    box_color, label_text = (0, 0, 255), f"ID {id} | FALL DETECTED!"
                elif dwell_time >= max_dwell_time:
                    box_color, label_text = (0, 0, 255), f"ID {id} | {format_time(dwell_time)} (LONG STAY)"
                else:
                    box_color, label_text = (0, 255, 0), f"ID {id} | {format_time(dwell_time)}"

                # cv2.circle(heatmap_accumulator, (cx, cy), 35, 0.3, -1)   ##########
                # cv2.circle(heatmap_accumulator, (cx, cy), 45, 5.0, -1)    ####
                cv2.circle(heatmap_accumulator, (cx, int(y2)), 45, 5.0, -1)

                cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), box_color, 2)
                cv2.circle(frame, (cx, cy), 4, (0, 255, 255), -1)
                cv2.putText(frame, label_text, (int(x1), int(y1) - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, box_color, 2)

                for z in zones:
                    sx, sy = z["start"]
                    ex, ey = z["end"]
                    zx1, zy1 = min(sx, ex), min(sy, ey)
                    zx2, zy2 = max(sx, ex), max(sy, ey)
                    if zx1 <= cx <= zx2 and zy1 <= cy <= zy2:
                        z["live_count"] += 1

                # दोनों दिशाओं (Up-Down और Left-Right) से Entry / Exit गिनना
                if id in previous_positions:
                    prev_x, prev_y = previous_positions[id]
                    
                    # ऊपर से नीचे या बाएं से दाएं जाने पर Entry गिनना
                    if ((prev_y < line_y and cy >= line_y) or (prev_x < line_x and cx >= line_x)) and id not in counted_entry_ids:
                        entry_count += 1
                        counted_entry_ids.add(id)
                    
                    # नीचे से ऊपर या दाएं से बाएं जाने पर Exit गिनना
                    elif ((prev_y > line_y and cy <= line_y) or (prev_x > line_x and cx <= line_x)) and id not in counted_exit_ids:
                        exit_count += 1
                        counted_exit_ids.add(id)
                        
                previous_positions[id] = (cx, cy)


    if show_heatmap:
        # # hm_clip = np.clip(heatmap_accumulator * 4, 0, 255).astype(np.uint8)  ######
        # hm_clip = np.clip(heatmap_accumulator * 8, 0, 255).astype(np.uint8)

        # hm_blur = cv2.GaussianBlur(hm_clip, (31, 31), 0)
        # hm_color = cv2.applyColorMap(hm_blur, cv2.COLORMAP_JET)
        # # frame = cv2.addWeighted(frame, 0.7, hm_color, 0.3, 0)     ######
        # frame = cv2.addWeighted(frame, 0.6, hm_color, 0.4, 0)
            
        hm_clip = np.clip(heatmap_accumulator * 60, 0, 255).astype(np.uint8)
        hm_blur = cv2.GaussianBlur(hm_clip, (35, 35), 0)
        hm_color = cv2.applyColorMap(hm_blur, cv2.COLORMAP_JET)
        # जहाँ कोई नहीं है (नीला हिस्सा) वहाँ असली वीडियो साफ़ दिखे, और जहाँ भीड़ है वहाँ रंग दिखें
        mask = hm_blur > 15
        blended = cv2.addWeighted(frame, 0.5, hm_color, 0.5, 0)
        frame[mask] = blended[mask]



    cv2.line(frame, (0, line_y), (width, line_y), (0, 0, 255), 2)
    cv2.line(frame, (line_x, 0), (line_x, height), (0, 0, 255), 2)

    cv2.putText(frame, "ENTRY / EXIT LINE", (width - 150, line_y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)

    if drawing and start_point and current_mouse_pos:
        cv2.rectangle(frame, start_point, current_mouse_pos, (255, 255, 255), 2)

    for z in zones:
        col = tuple(z["color"])
        sx, sy = z["start"]
        ex, ey = z["end"]
        cv2.rectangle(frame, (sx, sy), (ex, ey), col, 2)
        cv2.putText(frame, f"{z['label']} | Live: {z['live_count']}", (sx, sy - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 2)

    stats = [
        (f"Total Live People: {total_people_live}", (255, 255, 255)),
        (f"Inward Entries:    {entry_count}", (0, 255, 0)),
        (f"Outward Exits:     {exit_count}", (0, 0, 255)),
        (f"Active Zones:      {len(zones)}", (255, 255, 0)),
        (f"Heatmap (Press H): {'ON' if show_heatmap else 'OFF'}", (0, 255, 255)),
        (f"Max Dwell Time:    {format_time(max_current_dwell)}", (255, 150, 255))
    ]
    for i, (text, color) in enumerate(stats):
        y_pos = 30 + (i * 28)
        cv2.putText(frame, text, (15, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3)
        cv2.putText(frame, text, (15, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

    if fall_detected_in_frame:
        cv2.putText(frame, "MEDICAL EMERGENCY: FALL DETECTED!", (int(width / 2) - 180, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
        if time.time() - last_voice_time > voice_cooldown:
            speak_alert("Emergency alert! A person has fallen down. Medical assistance required.")
            last_voice_time = time.time()
        if time.time() - last_alert_time > alert_cooldown:
            fall_img = f"alerts/fall_{datetime.now().strftime('%H_%M_%S')}.jpg"
            cv2.imwrite(fall_img, frame)
            threading.Thread(target=send_telegram_alert, args=(fall_img, "PERSON FALL DETECTED", total_people_live), daemon=True).start()
            last_alert_time = time.time()
    elif total_people_live > max_people_limit:
        cv2.putText(frame, "CRITICAL OVERCROWD ALERT", (int(width / 2) - 140, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 255), 2)
        if time.time() - last_voice_time > voice_cooldown:
            speak_alert(f"Warning! Overcrowding detected. {total_people_live} people in the area.")
            last_voice_time = time.time()
        if time.time() - last_alert_time > alert_cooldown:
            alert_img_path = f"alerts/alert_{datetime.now().strftime('%H_%M_%S')}.jpg"
            cv2.imwrite(alert_img_path, frame)
            threading.Thread(target=send_telegram_alert, args=(alert_img_path, "OVERCROWD ALERT", total_people_live), daemon=True).start()
            last_alert_time = time.time()

    if time.time() - last_csv_time > csv_save_interval:
        zone_str = "; ".join([f"{z['label']}:{z['live_count']}" for z in zones])
        with open(CSV_FILE, "a", newline="") as f:
            csv.writer(f).writerow([datetime.now().strftime('%Y-%m-%d %H:%M:%S'), total_people_live, entry_count, exit_count, max_current_dwell, zone_str])
        last_csv_time = time.time()

    cv2.imwrite("live_frame.jpg", frame)
    cv2.imshow("AI Crowd Monitoring System", frame)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        break
    elif key == ord('c'):
        zones.clear()
        save_zones()
    elif key == ord('f'):
        fullscreen = not fullscreen
        cv2.setWindowProperty("AI Crowd Monitoring System", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN if fullscreen else cv2.WINDOW_NORMAL)
    elif key == ord('h'):
        show_heatmap = not show_heatmap
cap.release()
cv2.destroyAllWindows()
