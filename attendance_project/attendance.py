import cv2
import os
import json
import numpy as np
import pyautogui
from datetime import datetime
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment
from deepface import DeepFace

STUDENTS_FOLDER = "students"
DATA_FILE = "students_data.json"
EXCEL_FILE = "attendance.xlsx"

def load_students():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}

def setup_excel(students):
    today = datetime.now().strftime("%Y-%m-%d")
    if os.path.exists(EXCEL_FILE):
        wb = openpyxl.load_workbook(EXCEL_FILE)
    else:
        wb = openpyxl.Workbook()
        if "Sheet" in wb.sheetnames:
            del wb["Sheet"]

    if today not in wb.sheetnames:
        ws = wb.create_sheet(title=today)
        headers = ["Student ID", "Name", "Date", "Time", "Status"]
        header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.fill = header_fill
            cell.font = Font(color="FFFFFF", bold=True, size=12)
            cell.alignment = Alignment(horizontal="center")
        ws.column_dimensions['A'].width = 15
        ws.column_dimensions['B'].width = 25
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 15
        ws.column_dimensions['E'].width = 15

        absent_fill = PatternFill(start_color="FFE0E0", end_color="FFE0E0", fill_type="solid")
        row = 2
        for sid, name in students.items():
            ws.cell(row=row, column=1, value=sid)
            ws.cell(row=row, column=2, value=name)
            ws.cell(row=row, column=3, value=today)
            ws.cell(row=row, column=4, value="--")
            sc = ws.cell(row=row, column=5, value="Absent")
            sc.fill = absent_fill
            sc.font = Font(color="CC0000", bold=True)
            sc.alignment = Alignment(horizontal="center")
            row += 1
        wb.save(EXCEL_FILE)
        print(f"✅ Excel sheet created for {today}")
    return wb, today

def mark_present(wb, today, student_id):
    ws = wb[today]
    now = datetime.now().strftime("%I:%M %p")
    present_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    for row in ws.iter_rows(min_row=2):
        if row[0].value == student_id:
            if row[4].value != "Present":
                row[3].value = now
                row[4].value = "Present"
                row[4].fill = present_fill
                row[4].font = Font(color="006100", bold=True)
                row[4].alignment = Alignment(horizontal="center")
                wb.save(EXCEL_FILE)
                return True
    return False

def detect_faces(frame):
    """Detect faces using OpenCV and return face locations"""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))
    return faces

def run_attendance():
    students = load_students()
    if not students:
        print("❌ No students registered! Run register.py first.")
        return

    student_photos = {}
    for sid, name in students.items():
        photo_path = os.path.join(STUDENTS_FOLDER, f"{sid}.jpg")
        if os.path.exists(photo_path):
            student_photos[sid] = {"name": name, "photo": photo_path}
            print(f"✅ Loaded: {name} ({sid})")
        else:
            print(f"⚠️ Photo missing for {sid}")

    wb, today = setup_excel(students)
    marked_today = set()
    face_labels = {}  # Store label for each detected face position

    print("\n===== ATTENDANCE SYSTEM RUNNING =====")
    print("Make sure BlueStacks is open with Xiaomi Home camera!")
    print("Press Q to stop.\n")

    cv2.namedWindow("Attendance System - Mi Home 360", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("Attendance System - Mi Home 360", 900, 600)

    frame_count = 0

    while True:
        screenshot = pyautogui.screenshot()
        frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
        frame_count += 1

        # Detect faces every frame using OpenCV (fast)
        faces = detect_faces(frame)

        # Process with DeepFace every 60 frames (slow but accurate)
        if frame_count % 60 == 0:
            temp_path = "C:/attendance_project/temp_frame.jpg"
            cv2.imwrite(temp_path, frame)
            face_labels = {}

            for sid, data in student_photos.items():
                try:
                    result = DeepFace.verify(
                        img1_path=temp_path,
                        img2_path=data["photo"],
                        model_name="Facenet",
                        enforce_detection=False,
                        distance_metric="cosine",
                        threshold=0.5
                    )
                    if result["verified"]:
                        face_labels[sid] = {
                            "name": data["name"],
                            "verified": True
                        }
                        if sid not in marked_today:
                            if mark_present(wb, today, sid):
                                marked_today.add(sid)
                                print(f"✅ PRESENT: {data['name']} ({sid}) at {datetime.now().strftime('%I:%M %p')}")
                    else:
                        face_labels[sid] = {
                            "name": "Unknown",
                            "verified": False
                        }
                except Exception as e:
                    pass

            if os.path.exists(temp_path):
                os.remove(temp_path)

        # Draw face boxes
        for (x, y, w, h) in faces:
            # Find if any verified student matches
            matched_name = "Unknown"
            color = (0, 0, 255)  # Red for unknown

            for sid, label in face_labels.items():
                if label["verified"]:
                    matched_name = label["name"]
                    color = (0, 255, 0)  # Green for known
                    break

            # Draw rectangle
            cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)

            # Draw name background
            cv2.rectangle(frame, (x, y+h), (x+w, y+h+35), color, cv2.FILLED)

            # Draw name text
            cv2.putText(frame, matched_name, (x+6, y+h+25),
                       cv2.FONT_HERSHEY_DUPLEX, 0.7, (255, 255, 255), 1)

        # Draw status panel on top
        cv2.rectangle(frame, (0, 0), (400, 100), (0, 0, 0), cv2.FILLED)
        cv2.putText(frame, f"Present: {len(marked_today)}/{len(students)}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.putText(frame, "Press Q to stop", (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)
        cv2.putText(frame, datetime.now().strftime("%Y-%m-%d %I:%M:%S %p"), (10, 90),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

        # Draw present students list
        y_pos = 130
        for sid in marked_today:
            name = students.get(sid, sid)
            cv2.rectangle(frame, (0, y_pos-20), (300, y_pos+10), (0, 100, 0), cv2.FILLED)
            cv2.putText(frame, f"✓ {sid}: {name}", (10, y_pos),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            y_pos += 35

        cv2.imshow("Attendance System - Mi Home 360", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == ord('Q'):
            break

    cv2.destroyAllWindows()
    print(f"\n✅ Attendance saved to {EXCEL_FILE}")
    print(f"Total Present: {len(marked_today)}/{len(students)}")

if __name__ == "__main__":
    run_attendance()
