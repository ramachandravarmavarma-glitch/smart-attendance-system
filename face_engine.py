import os
import cv2
import numpy as np

from insightface.app import FaceAnalysis


# =========================================================
# INSIGHTFACE MODEL (OPTIMIZED FOR HIGH SPEED & ACCURACY)
# =========================================================

# Only load detection and recognition (skip 3D landmarks, 2D landmarks, and gender/age)
# This provides a 4x to 5x speedup on CPU!
face_app = FaceAnalysis(
    name="buffalo_l",
    allowed_modules=["detection", "recognition"],
    providers=["CPUExecutionProvider"]
)

face_app.prepare(
    ctx_id=0,
    det_size=(320, 320),
    det_thresh=0.5
)


# =========================================================
# NORMALIZE EMBEDDING
# =========================================================

def normalize_embedding(embedding):

    if embedding is None:
        return None

    embedding = embedding.astype(np.float32)

    norm = np.linalg.norm(embedding)

    if norm == 0:
        return None

    return embedding / norm


# =========================================================
# GET EMBEDDING FROM IMAGE
# =========================================================

def get_face_embedding(image_path):

    if not os.path.exists(image_path):
        return None

    image = cv2.imread(image_path)

    if image is None:
        return None

    # Downscale large images for CPU inference speed
    h, w = image.shape[:2]
    max_dim = 640
    if max(h, w) > max_dim:
        scale = max_dim / float(max(h, w))
        image = cv2.resize(
            image,
            (int(w * scale), int(h * scale)),
            interpolation=cv2.INTER_AREA
        )

    faces = face_app.get(image)

    if not faces:
        return None

    # Largest face
    face = max(
        faces,
        key=lambda f:
        (f.bbox[2] - f.bbox[0]) *
        (f.bbox[3] - f.bbox[1])
    )

    return normalize_embedding(
        face.embedding
    )


# =========================================================
# GET EMBEDDING FROM CAMERA FRAME
# =========================================================

def get_embedding_from_bytes(image_bytes):

    image_array = np.frombuffer(
        image_bytes,
        dtype=np.uint8
    )

    image = cv2.imdecode(
        image_array,
        cv2.IMREAD_COLOR
    )

    if image is None:
        return None

    # Downscale large frames for faster recognition
    h, w = image.shape[:2]
    max_dim = 640
    if max(h, w) > max_dim:
        scale = max_dim / float(max(h, w))
        image = cv2.resize(
            image,
            (int(w * scale), int(h * scale)),
            interpolation=cv2.INTER_AREA
        )

    faces = face_app.get(image)

    if not faces:
        return None

    # Largest face
    face = max(
        faces,
        key=lambda f:
        (f.bbox[2] - f.bbox[0]) *
        (f.bbox[3] - f.bbox[1])
    )

    embedding = normalize_embedding(
        face.embedding
    )

    return embedding


# =========================================================
# INCREMENTAL EMBEDDING CACHING
# =========================================================

def save_incremental_embedding(student_id, image_number, filepath):
    """
    Extracts face embedding from a newly captured registration image,
    caches it to disk so shot 5 doesn't block re-processing all images.
    Returns (True, embedding) if face is found, or (False, None) if not.
    """
    emb = get_face_embedding(filepath)
    if emb is None:
        return False, None

    dataset_folder = os.path.join(
        "dataset",
        str(student_id)
    )
    os.makedirs(dataset_folder, exist_ok=True)

    emb_path = os.path.join(
        dataset_folder,
        f"emb_{image_number}.npy"
    )
    try:
        np.save(emb_path, emb)
    except Exception as e:
        print(f"Warning: Could not save cached embedding {emb_path}: {e}")

    return True, emb


# =========================================================
# GENERATE STUDENT EMBEDDING
# =========================================================

def generate_student_embedding(student_id):

    dataset_folder = os.path.join(
        "dataset",
        str(student_id)
    )

    encoding_folder = "encodings"

    os.makedirs(
        encoding_folder,
        exist_ok=True
    )

    embeddings = []

    for i in range(1, 6):

        # 1. Try to load cached incremental embedding
        emb_path = os.path.join(
            dataset_folder,
            f"emb_{i}.npy"
        )
        if os.path.exists(emb_path):
            try:
                emb = np.load(emb_path)
                emb = normalize_embedding(emb)
                if emb is not None:
                    embeddings.append(emb)
                    continue
            except Exception:
                pass

        # 2. Fallback to computing from image file
        image_path = os.path.join(
            dataset_folder,
            f"{i}.jpg"
        )

        embedding = get_face_embedding(
            image_path
        )

        if embedding is None:
            print(
                f"Failed to process image {i}"
            )
            continue

        embeddings.append(
            embedding
        )

        try:
            np.save(emb_path, embedding)
        except Exception:
            pass

    if not embeddings:

        print(
            "No valid face embeddings found."
        )

        return False

    # Average embeddings
    final_embedding = np.mean(
        embeddings,
        axis=0
    )

    final_embedding = normalize_embedding(
        final_embedding
    )

    if final_embedding is None:
        return False

    # Save embedding
    encoding_path = os.path.join(
        encoding_folder,
        f"{student_id}.npy"
    )

    np.save(
        encoding_path,
        final_embedding
    )

    print(
        f"Saved face encoding to: {encoding_path}"
    )

    # Invalidate in-memory cache
    load_registered_faces(force_reload=True)

    return True


# =========================================================
# LOAD REGISTERED FACES
# =========================================================

_known_faces_cache = None


def load_registered_faces(force_reload=False):

    global _known_faces_cache

    if _known_faces_cache is not None and not force_reload:
        return _known_faces_cache

    encoding_folder = "encodings"

    known_faces = {}

    if not os.path.exists(
        encoding_folder
    ):
        _known_faces_cache = known_faces
        return known_faces

    for filename in os.listdir(
        encoding_folder
    ):

        if not filename.endswith(".npy"):
            continue

        student_id = os.path.splitext(
            filename
        )[0]

        path = os.path.join(
            encoding_folder,
            filename
        )

        try:

            embedding = np.load(
                path
            )

            embedding = normalize_embedding(
                embedding
            )

            if embedding is not None:

                known_faces[
                    str(student_id)
                ] = embedding

        except Exception as e:

            print(
                f"Could not load {filename}: {e}"
            )

    _known_faces_cache = known_faces
    return known_faces


# =========================================================
# RECOGNIZE FACE
# =========================================================

def recognize_face(
    image_bytes,
    threshold=0.45
):

    embedding = get_embedding_from_bytes(
        image_bytes
    )

    if embedding is None:

        return {
            "face_detected": False,
            "recognized": False,
            "student_id": None,
            "confidence": 0
        }

    known_faces = load_registered_faces()

    if not known_faces:

        return {
            "face_detected": True,
            "recognized": False,
            "student_id": None,
            "confidence": 0
        }

    best_student = None
    best_similarity = -1

    # Cosine similarity
    for student_id, known_embedding in known_faces.items():

        similarity = float(
            np.dot(
                embedding,
                known_embedding
            )
        )

        if similarity > best_similarity:

            best_similarity = similarity

            best_student = student_id

    # Check threshold
    if best_similarity >= threshold:

        return {
            "face_detected": True,
            "recognized": True,
            "student_id": best_student,
            "confidence": round(
                best_similarity * 100,
                2
            )
        }

    return {
        "face_detected": True,
        "recognized": False,
        "student_id": None,
        "confidence": round(
            max(0, best_similarity * 100),
            2
        )
    }


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":

    print()
    print("=" * 50)
    print("SMART ATTENDANCE FACE ENGINE")
    print("=" * 50)

    print("InsightFace model loaded.")

    faces = load_registered_faces()

    print(
        f"Registered face embeddings: {len(faces)}"
    )

    for student_id in faces:

        print(
            f"  ✓ {student_id}"
        )

    print("=" * 50)