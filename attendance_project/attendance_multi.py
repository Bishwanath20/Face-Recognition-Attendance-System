import cv2
import os
import json
import numpy as np
import pyautogui
from datetime import datetime
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment
from deepface import DeepFace
import time

STUDENTS_FOLDER = "students"
DATA_FILE = "students_data.json"
EXCEL_FILE = "attendance.xlsx"

def load_students():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {}

def get_name(data):
    if isinstance(data, dict):
        return data["name"]
    return data

def get_email(data):
    if isinstance(data, dict):
        return data.get("email", "")
    return ""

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
        headers = ["Student ID", "Name", "Email", "Date", "Time", "Status"]
        header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.fill = header_fill
            cell.font = Font(color="FFFFFF", bold=True, size=12)
            cell.alignment = Alignment(horizontal="center")
        ws.column_dimensions['A'].width = 15
        ws.column_dimensions['B'].width = 25
        ws.column_dimensions['C'].width = 30
        ws.column_dimensions['D'].width = 15
        ws.column_dimensions['E'].width = 15
        ws.column_dimensions['F'].width = 15

        absent_fill = PatternFill(start_color="FFE0E0", end_color="FFE0E0", fill_type="solid")
        row = 2
        for sid, data in students.items():
            name = get_name(data)
            email = get_email(data)
            ws.cell(row=row, column=1, value=sid)
            ws.cell(row=row, column=2, value=name)
            ws.cell(row=row, column=3, value=email)
            ws.cell(row=row, column=4, value=today)
            ws.cell(row=row, column=5, value="--")
            sc = ws.cell(row=row, column=6, value="Absent")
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
            if row[5].value != "Present":
                row[4].value = now
                row[5].value = "Present"
                row[5].fill = present_fill
                row[5].font = Font(color="006100", bold=True)
                row[5].alignment = Alignment(horizontal="center")
                wb.save(EXCEL_FILE)
                return True
    return False

def detect_and_crop_faces(frame):
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(80, 80)
    )
    cropped_faces = []
    for (x, y, w, h) in faces:
        padding = 30
        x1 = max(0, x - padding)
        y1 = max(0, y - padding)
        x2 = min(frame.shape[1], x + w + padding)
        y2 = min(frame.shape[0], y + h + padding)
        face_crop = frame[y1:y2, x1:x2]
        cropped_faces.append({
            "image": face_crop,
            "location": (x, y, w, h)
        })
    return cropped_faces

def run_attendance():
    students = load_students()
    if not students:
        print("❌ No students registered! Run register.py first.")
        return

    student_photos = {}
    for sid, data in students.items():
        name = get_name(data)
        photo_path = os.path.join(STUDENTS_FOLDER, f"{sid}.jpg")
        if os.path.exists(photo_path):
            student_photos[sid] = {"name": name, "photo": photo_path}
            print(f"✅ Loaded: {name} ({sid})")
        else:
            print(f"⚠️ Photo missing for {sid}")

    if not student_photos:
        print("❌ No student photos found!")
        return

    wb, today = setup_excel(students)
    marked_today = set()

    print("\n===== MULTI-FACE ATTENDANCE SYSTEM =====")
    print(f"Registered students: {len(student_photos)}")
    print("Running silently - watching BlueStacks screen...")
    print("Students can stand together or one by one!")
    print("Press Ctrl+C to stop.\n")

    frame_count = 0

    while True:
        try:
            screenshot = pyautogui.screenshot()
            frame = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            frame_count += 1

            if frame_count % 10 == 0:
                print(f"🔍 Scanning frame {frame_count} | Present: {len(marked_today)}/{len(students)}")

                cropped_faces = detect_and_crop_faces(frame)
                print(f"   Found {len(cropped_faces)} face(s) in frame")

                if len(cropped_faces) == 0:
                    print("   ⚠️ No faces detected - make sure students are visible!")
                    continue

                for face_idx, face_data in enumerate(cropped_faces):
                    face_img = face_data["image"]
                    temp_face_path = f"C:/attendance_project/temp_face_{face_idx}.jpg"
                    cv2.imwrite(temp_face_path, face_img)

                    for sid, data in student_photos.items():
                        if sid in marked_today:
                            continue
                        try:
                            result = DeepFace.verify(
                                img1_path=temp_face_path,
                                img2_path=data["photo"],
                                model_name="Facenet",
                                enforce_detection=False,
                                distance_metric="cosine",
                                threshold=0.5,
                                silent=True
                            )
                            if result["verified"]:
                                if mark_present(wb, today, sid):
                                    marked_today.add(sid)
                                    print(f"\n   ✅ PRESENT: {data['name']} ({sid}) at {datetime.now().strftime('%I:%M %p')}\n")
                        except Exception:
                            pass

                    if os.path.exists(temp_face_path):
                        os.remove(temp_face_path)

                if len(marked_today) == len(student_photos):
                    print("\n🎉 All students marked present!")
                    break

            time.sleep(0.1)

        except KeyboardInterrupt:
            break

    print(f"\n✅ Attendance saved to {EXCEL_FILE}")
    print(f"Total Present: {len(marked_today)}/{len(students)}")

    print("\n===== ATTENDANCE SUMMARY =====")
    for sid, data in students.items():
        name = get_name(data)
        status = "✅ Present" if sid in marked_today else "❌ Absent"
        print(f"  {sid} | {name} | {status}")

if __name__ == "__main__":
    run_attendance()