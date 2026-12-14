import torch
import os
import cv2
import numpy as np
from torchvision import transforms
from .models.mini_fasnet import MiniFASNetV2

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "models", "2.7_80x80_MiniFASNetV2.pth")

# ===== LOAD MODEL =====
model = MiniFASNetV2().to(DEVICE)
state_dict = torch.load(MODEL_PATH, map_location=DEVICE)

clean_state = {}
for k, v in state_dict.items():
    clean_state[k.replace("module.", "")] = v

model.load_state_dict(clean_state, strict=False)
model.eval()

# ===== TRANSFORM =====
transform = transforms.Compose([
    transforms.ToTensor(),
    transforms.Resize((80, 80)),
    transforms.Normalize(mean=[0.5, 0.5, 0.5],
                         std=[0.5, 0.5, 0.5])
])

# ===== SCREEN TEXTURE CHECK =====
def detect_screen_texture(face):
    gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 100, 200)
    edge_ratio = np.sum(edges > 0) / edges.size
    return edge_ratio < 0.02

# ===== MAIN DL FUNCTION =====
def deep_anti_spoof_temporal(frame, face_box):
    x, y, w, h = face_box
    scores = []

    for _ in range(6):
        face = frame[y:y+h, x:x+w]
        if face.size == 0:
            continue

        if detect_screen_texture(face):
            return False, 1.0, 0.0  # definite screen

        face = cv2.resize(face, (80, 80))
        face = cv2.cvtColor(face, cv2.COLOR_BGR2RGB)
        face = transform(face).unsqueeze(0).to(DEVICE)

        with torch.no_grad():
            out = model(face)
            prob = torch.softmax(out, dim=1)[0][1].item()
            scores.append(prob)

    if len(scores) == 0:
        return False, 1.0, 0.0

    avg = float(np.mean(scores))
    var = float(np.var(scores))

    print(f"🧪 Spoof scores: {scores}")
    print(f"📊 Avg: {avg:.3f} | Var: {var:.6f}")

# HARD SPOOF BLOCK ONLY
    if avg > 0.65:
        return False, avg, var   # very strong spoof confidence

# Otherwise DL is inconclusive → trust liveness
    return True, avg, var



