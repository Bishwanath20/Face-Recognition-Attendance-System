import cv2
import os
import json

STUDENTS_FOLDER = "students"
DATA_FILE = "students_data.json"
os.makedirs(STUDENTS_FOLDER, exist_ok=True)

def load_students():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            raw = json.load(f)
        # Normalize any old plain-string entries to dict format
        normalized = {}
        for sid, data in raw.items():
            if isinstance(data, str):
                normalized[sid] = {"name": data, "email": ""}
            else:
                normalized[sid] = data
        return normalized
    return {}

def save_students(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def register_student():
    students = load_students()
    print("\n===== STUDENT REGISTRATION =====")
    student_id = input("Enter Student ID (e.g. S001): ").strip()
    student_name = input("Enter Student Name: ").strip()
    student_email = input("Enter Student Email: ").strip()

    if student_id in students:
        print(f"Student ID {student_id} already exists!")
        return

    print(f"\nOpening camera for {student_name}...")
    print("Press SPACE to capture | Q to quit")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("ERROR: Could not open webcam!")
        return

    captured = False
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        display = frame.copy()
        cv2.putText(display, f"{student_name} ({student_id})", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.putText(display, "SPACE=capture | Q=quit", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)
        cv2.imshow("Register Student", display)

        key = cv2.waitKey(1) & 0xFF
        if key == ord(' '):
            photo_path = os.path.join(STUDENTS_FOLDER, f"{student_id}.jpg")
            cv2.imwrite(photo_path, frame)
            print(f"\n✅ Photo saved: {photo_path}")
            captured = True
            break
        elif key == ord('q'):
            print("Cancelled.")
            break

    cap.release()
    cv2.destroyAllWindows()

    if captured:
        students[student_id] = {
            "name": student_name,
            "email": student_email
        }
        save_students(students)
        print(f"✅ {student_name} ({student_id}) - {student_email} registered!")

def list_students():
    students = load_students()
    if not students:
        print("\nNo students registered yet.")
        return
    print("\n===== REGISTERED STUDENTS =====")
    for sid, data in students.items():
        print(f"  {sid} - {data['name']} - {data['email']}")

def delete_student():
    students = load_students()
    list_students()
    sid = input("\nEnter Student ID to delete: ").strip()
    if sid in students:
        del students[sid]
        save_students(students)
        photo = os.path.join(STUDENTS_FOLDER, f"{sid}.jpg")
        if os.path.exists(photo):
            os.remove(photo)
        print(f"✅ Student {sid} deleted!")
    else:
        print("Student ID not found!")

def main():
    while True:
        print("\n===== REGISTRATION MENU =====")
        print("1. Register new student")
        print("2. List all students")
        print("3. Delete a student")
        print("4. Exit")
        choice = input("Choose option: ").strip()
        if choice == "1":
            register_student()
        elif choice == "2":
            list_students()
        elif choice == "3":
            delete_student()
        elif choice == "4":
            break
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    main()