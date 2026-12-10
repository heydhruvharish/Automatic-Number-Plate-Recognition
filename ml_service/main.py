from ultralytics import YOLO
import cv2
import torch

model=YOLO("yolo26s.pt")

cap=cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

if not cap.isOpened():
    print("Cannot access webcam")
    exit()

print("Object detection started")
print("Press Q to exit")

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

window_name = "Object detection"

# Set it to full screen 
cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
cv2.setWindowProperty(window_name, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)


while True:
    
    ret,frame=cap.read() #ret is T/F and frame is (height,width,3)
    
    if not ret:
        print("Failed to capture frame")
        break
    
    results=model.predict(
        frame,
        conf=0.5,
        imgsz=416,
        device=device,
        verbose=False
    )
    #Draw boxes
    annotated_frame=results[0].plot()
    
    #Display the output
    cv2.imshow("Object detection",annotated_frame)
    
    #Exit when q pressed
    if cv2.waitKey(1) == ord('q'):
        break
    
cap.release()
cv2.destroyAllWindows()