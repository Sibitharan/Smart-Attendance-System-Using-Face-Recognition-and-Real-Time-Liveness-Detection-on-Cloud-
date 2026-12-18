
import os
import cv2
import torch
import numpy as np

from .models.mini_fasnet import MiniFASNetV2


# ================= CONFIGURATION =================

DEVICE = torch.device(
    "cuda" if torch.cuda.is_available() else "cpu"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(
    BASE_DIR,
    "models",
    "2.7_80x80_MiniFASNetV2.pth"
)

# Provisional threshold.
# Validate this using genuine-face and spoof test samples.
REAL_FACE_THRESHOLD = float(
    os.getenv("REAL_FACE_THRESHOLD", "0.65")
)

if not 0.0 <= REAL_FACE_THRESHOLD <= 1.0:
    raise ValueError(
        "REAL_FACE_THRESHOLD must be between 0 and 1"
    )


# ================= LOAD MODEL =================

if not os.path.isfile(MODEL_PATH):
    raise FileNotFoundError(
        f"MiniFASNet checkpoint not found: {MODEL_PATH}"
    )

model = MiniFASNetV2(
    embedding_size=128,
    conv6_kernel=(5, 5),
    drop_p=0.2,
    num_classes=3,
    img_channel=3
).to(DEVICE)

state_dict = torch.load(
    MODEL_PATH,
    map_location=DEVICE,
    weights_only=True
)

clean_state = {}

for key, value in state_dict.items():
    clean_key = key.replace("module.", "", 1)
    clean_state[clean_key] = value

# Strict loading ensures checkpoint architecture compatibility.
model.load_state_dict(
    clean_state,
    strict=True
)

model.eval()

print("MiniFASNetV2 model loaded successfully.")
print(f"Device: {DEVICE}")


def prepare_face_crop(frame, face_box, scale=2.7):
    """
    Prepare an 80x80 face crop using the original
    MiniVision CropImage bounding-box calculation.
    """

    if frame is None or not isinstance(frame, np.ndarray):
        return None

    if frame.ndim != 3 or frame.shape[2] != 3:
        return None

    try:
        x, y, box_w, box_h = map(int, face_box)
    except (TypeError, ValueError):
        return None

    if box_w <= 0 or box_h <= 0:
        return None

    src_h, src_w = frame.shape[:2]

    if src_h < 2 or src_w < 2:
        return None

    # Original MiniVision scale calculation
    scale = min(
        (src_h - 1) / box_h,
        (src_w - 1) / box_w,
        scale
    )

    new_width = box_w * scale
    new_height = box_h * scale

    center_x = box_w / 2 + x
    center_y = box_h / 2 + y

    left_top_x = center_x - new_width / 2
    left_top_y = center_y - new_height / 2

    right_bottom_x = center_x + new_width / 2
    right_bottom_y = center_y + new_height / 2

    # Adjust left boundary
    if left_top_x < 0:
        right_bottom_x -= left_top_x
        left_top_x = 0

    # Adjust top boundary
    if left_top_y < 0:
        right_bottom_y -= left_top_y
        left_top_y = 0

    # Adjust right boundary
    if right_bottom_x > src_w - 1:
        left_top_x -= right_bottom_x - src_w + 1
        right_bottom_x = src_w - 1

    # Adjust bottom boundary
    if right_bottom_y > src_h - 1:
        left_top_y -= right_bottom_y - src_h + 1
        right_bottom_y = src_h - 1

    left_top_x = int(left_top_x)
    left_top_y = int(left_top_y)
    right_bottom_x = int(right_bottom_x)
    right_bottom_y = int(right_bottom_y)

    face_crop = frame[
        left_top_y:right_bottom_y + 1,
        left_top_x:right_bottom_x + 1
    ]

    if face_crop.size == 0:
        return None

    face_crop = cv2.resize(
        face_crop,
        (80, 80)
    )

    return face_crop


def prepare_model_input(face_crop):
    """
    Convert an 80x80 BGR face crop into MiniFASNetV2 input tensor.
    Keeps pixel values in the 0-255 range.
    """

    if face_crop is None or not isinstance(face_crop, np.ndarray):
        return None

    if face_crop.shape != (80, 80, 3):
        return None

    if face_crop.dtype != np.uint8:
        return None

    face_tensor = torch.from_numpy(
        face_crop.transpose((2, 0, 1)).copy()
    ).float().unsqueeze(0)

    return face_tensor


def deep_anti_spoof_temporal(samples, return_scores=False):
    """
    Analyse multiple webcam frames using MiniFASNetV2.

    Returns:
        Default: (is_real, average, variance)
        If return_scores=True:
            (is_real, average, variance, real_scores)
    """

    import math

    def make_result(is_real, avg, variance, scores):
        if return_scores:
            return is_real, avg, variance, scores
        return is_real, avg, variance

    if not isinstance(samples, (list, tuple)) or len(samples) < 6:
        print("Not enough frames for anti-spoof analysis.")
        return make_result(False, 0.0, 0.0, [])

    real_scores = []

    for index, sample in enumerate(samples):

        if not isinstance(sample, (list, tuple)) or len(sample) != 2:
            print(f"Invalid sample: {index + 1}")
            return make_result(False, 0.0, 0.0, real_scores)

        frame, face_box = sample

        if frame is None or not isinstance(frame, np.ndarray):
            print(f"Invalid frame: {index + 1}")
            return make_result(False, 0.0, 0.0, real_scores)

        face_crop = prepare_face_crop(frame, face_box)

        if face_crop is None:
            print(f"Invalid face crop: {index + 1}")
            return make_result(False, 0.0, 0.0, real_scores)

        face_tensor = prepare_model_input(face_crop)

        if face_tensor is None:
            print(f"Tensor preparation failed: {index + 1}")
            return make_result(False, 0.0, 0.0, real_scores)

        try:
            with torch.inference_mode():
                output = model(face_tensor)
                probabilities = torch.softmax(output, dim=1)[0]
                real_probability = probabilities[1].item()
                real_scores.append(real_probability)

        except Exception as error:
            print(f"Model inference failed on frame {index + 1}: {error}")
            return make_result(False, 0.0, 0.0, real_scores)

        print(
            f"Frame {index + 1}: "
            f"Real probability = {real_probability:.4f}"
        )

    avg = float(np.mean(real_scores))
    variance = float(np.var(real_scores))

    required_frames = math.ceil(len(real_scores) * 5 / 6)

    passed_frames = sum(
        score >= REAL_FACE_THRESHOLD
        for score in real_scores
    )

    is_real = (
        avg >= REAL_FACE_THRESHOLD
        and passed_frames >= required_frames
    )

    print("\n========== ANTI-SPOOF RESULTS ==========")
    print(f"Real probabilities: {real_scores}")
    print(f"Average: {avg:.4f}")
    print(f"Variance: {variance:.6f}")
    print(f"Threshold: {REAL_FACE_THRESHOLD:.2f}")
    print(f"Passing frames: {passed_frames}/{len(real_scores)}")
    print(f"Required frames: {required_frames}")

    print(
        "Anti-spoof result: "
        + ("ACCEPTED" if is_real else "REJECTED")
    )

    return make_result(is_real, avg, variance, real_scores)
