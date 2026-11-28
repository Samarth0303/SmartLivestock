"""
SmartLivestock Cow Disease Image Classification Service Integration
Handles validation, preprocessing verification, communication with ML inference service,
and resilient CLI fallback execution.
"""

import os
import io
import json
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional
import urllib.request
import urllib.error

from fastapi import HTTPException, status
from PIL import Image

logger = logging.getLogger(__name__)

# Constants
MAX_IMAGE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/webp"
}

SCREENING_WARNING = (
    "Image classifications are computer-vision screening results and NOT a confirmed clinical "
    "veterinary diagnosis. Do not automatically mark an animal as clinically diagnosed or "
    "create confirmed disease records without veterinary assessment."
)

DISCLAIMER = (
    "AI output is a risk estimate for monitoring purposes and is not a veterinary diagnosis."
)

DEFAULT_ML_SERVICE_URL = os.getenv("ML_IMAGE_SERVICE_URL", "http://127.0.0.1:8001")


def get_ml_python_executable() -> Path:
    """Find the Python 3.11 executable in .venv-ml for CLI fallback."""
    project_root = Path(__file__).resolve().parents[3]
    candidate = project_root / ".venv-ml" / "Scripts" / "python.exe"
    if candidate.is_file():
        return candidate
    alt_candidate = Path("D:/Desktop/Samarth/VIT CODE APEX/.venv-ml/Scripts/python.exe")
    if alt_candidate.is_file():
        return alt_candidate
    raise FileNotFoundError(f"Could not locate .venv-ml Python executable at {candidate}")


def get_inference_script_path() -> Path:
    """Get the path to ml/inference_service.py."""
    project_root = Path(__file__).resolve().parents[3] / "dbms cp"
    candidate = project_root / "ml" / "inference_service.py"
    if candidate.is_file():
        return candidate
    alt_candidate = Path("D:/Desktop/Samarth/VIT CODE APEX/dbms cp/ml/inference_service.py")
    if alt_candidate.is_file():
        return alt_candidate
    raise FileNotFoundError("Could not locate ml/inference_service.py")


def validate_image_file(image_bytes: bytes, content_type: Optional[str] = None) -> Image.Image:
    """
    Validate image file size, declared content type, decodability, and convertibility to RGB.
    Returns the decoded PIL Image object in RGB mode.
    """
    if not image_bytes or len(image_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty file uploaded. Please upload a valid cow image."
        )

    if len(image_bytes) > MAX_IMAGE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Image file exceeds maximum permitted size of {MAX_IMAGE_SIZE_BYTES // (1024 * 1024)}MB."
        )

    if content_type and content_type.lower() not in ALLOWED_CONTENT_TYPES:
        if not content_type.lower().startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid file type '{content_type}'. Supported formats: JPEG, PNG, WebP."
            )

    # Verify PIL can open, decode, and convert the image to RGB
    try:
        with Image.open(io.BytesIO(image_bytes)) as raw_img:
            # Check format if detectable
            if raw_img.format and raw_img.format.upper() not in ["JPEG", "JPG", "PNG", "WEBP"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unsupported image format '{raw_img.format}'. Supported formats: JPEG, PNG, WebP."
                )
            # Fully decode pixel data
            raw_img.load()
            rgb_img = raw_img.convert("RGB")
            return rgb_img
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is not a valid or decipherable image."
        ) from exc


CLOSEUP_DISCLAIMER = (
    "No cow was independently detected in this close-up image. "
    "The result assumes the image is from a cow; species identity is unverified. "
    "This is an AI screening result, not a veterinary diagnosis."
)


def call_http_inference_service(
    image_bytes: bytes,
    species: str = "cow",
    image_mode: str = "whole_animal",
    service_url: str = DEFAULT_ML_SERVICE_URL
) -> Optional[Dict[str, Any]]:
    """
    Attempt to run inference through the running ML HTTP daemon service on port 8001.
    """
    query_params = {"species": species.lower(), "image_mode": (image_mode or "whole_animal").lower()}
    if (image_mode or "").lower() == "lesion_closeup":
        query_params["skip_cow_check"] = "1"
    query_str = urllib.parse.urlencode(query_params)
    predict_url = f"{service_url.rstrip('/')}/predict?{query_str}"
    req = urllib.request.Request(
        predict_url,
        data=image_bytes,
        headers={"Content-Type": "application/octet-stream"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            if resp.status == 200:
                body = resp.read().decode("utf-8")
                data = json.loads(body)
                if data.get("status") in ["success", "rejected", "verification_unavailable", "error"]:
                    return data
    except (urllib.error.URLError, TimeoutError, ConnectionRefusedError, OSError):
        # Service might not be running; fall back to CLI runner
        return None
    except Exception as e:
        logger.warning(f"ML HTTP inference returned error: {e}")
        return None
    return None


def call_cli_inference_runner(image_bytes: bytes, species: str = "cow", image_mode: str = "whole_animal") -> Dict[str, Any]:
    """
    Directly run the inference script with the .venv-ml Python interpreter.
    Used when the background HTTP service is starting or not active.
    """
    python_exe = get_ml_python_executable()
    script_path = get_inference_script_path()

    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        tmp.write(image_bytes)
        tmp_path = Path(tmp.name)

    try:
        cmd = [
            str(python_exe), str(script_path),
            "--image", str(tmp_path),
            "--species", species.lower(),
            "--image-mode", (image_mode or "whole_animal").lower()
        ]
        if (image_mode or "").lower() == "lesion_closeup":
            cmd.append("--skip-cow-check")
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            encoding="utf-8",
            errors="replace",
            timeout=120
        )
        stdout_raw = result.stdout or ""
        stderr_raw = result.stderr or ""
        if result.returncode != 0 and not stdout_raw.strip():
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"ML inference runner failed: {stderr_raw.strip() or 'Unknown error'}"
            )

        # Look for JSON payload in stdout (in case TF or YOLO emitted warnings/logs)
        data = None
        stdout_text = stdout_raw.strip()
        
        # Try full body parse first
        try:
            data = json.loads(stdout_text)
        except json.JSONDecodeError:
            pass

        # If not full body, search for innermost or outermost JSON object
        if not data and "{" in stdout_text and "}" in stdout_text:
            start_idx = stdout_text.find("{")
            end_idx = stdout_text.rfind("}") + 1
            try:
                data = json.loads(stdout_text[start_idx:end_idx])
            except json.JSONDecodeError:
                pass

        if not data:
            # Fallback line-by-line inspection
            lines = [line.strip() for line in stdout_text.splitlines() if line.strip()]
            for line in reversed(lines):
                if line.startswith("{") and line.endswith("}"):
                    try:
                        data = json.loads(line)
                        break
                    except json.JSONDecodeError:
                        continue

        if not data or not isinstance(data, dict):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Invalid response from ML inference runner: {stdout_raw}"
            )
        return data
    finally:
        if tmp_path.is_file():
            try:
                tmp_path.unlink()
            except Exception:
                pass


def classify_livestock_image(
    image_bytes: bytes,
    species: str = "Cow",
    image_mode: str = "whole_animal",
    filename: Optional[str] = None,
    content_type: Optional[str] = None,
    animal_id: Optional[int] = None,
    tag_number: Optional[str] = None
) -> Dict[str, Any]:
    """
    Main orchestration entrypoint for multi-species image disease classification.
    Supports Cow, Buffalo, Goat, Poultry.
    - If species is Cow and image_mode is 'lesion_closeup', runs disease classification without whole-animal YOLO verification requirement.
    Validates image, performs inference via HTTP or CLI fallback,
    and returns standardized result.
    """
    validate_image_file(image_bytes, content_type)

    norm_species = species.strip().lower()
    norm_mode = (image_mode or "whole_animal").strip().lower()
    if norm_species not in ["cow", "buffalo", "goat", "poultry"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported species '{species}'. Supported species for image classification are: Cow, Buffalo, Goat, Poultry. Sheep is not currently supported."
        )

    # 1. Try fast HTTP inference service (<100ms)
    result = call_http_inference_service(image_bytes, species=norm_species, image_mode=norm_mode)

    # 2. Fall back to direct CLI execution if HTTP service is offline
    if not result:
        result = call_cli_inference_runner(image_bytes, species=norm_species, image_mode=norm_mode)

    # Handle error or missing model
    if result.get("status") == "error":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("message", f"Inference error for species '{species}'")
        )

    # Handle verification unavailable
    if result.get("status") == "verification_unavailable":
        detail_msg = result.get("message", "Livestock verification is temporarily unavailable. Please retry shortly.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail_msg
        )

    # Handle two-stage rejection (e.g. for whole-animal cow detection rejection)
    if result.get("status") == "rejected":
        cow_detection = result.get("cow_detection", {})
        return {
            "status": "rejected",
            "cow_detected": False,
            "cow_confidence": cow_detection.get("cow_confidence", 0.0),
            "cow_count": cow_detection.get("cow_count", 0),
            "all_detections": cow_detection.get("all_detections", result.get("all_detections", [])),
            "species_verified": False,
            "species": result.get("species", norm_species.capitalize()),
            "image_mode": norm_mode,
            "predicted_class": None,
            "confidence": 0.0,
            "scores": {},
            "scores_percentage": {},
            "model_version": result.get("model_version", "v1.0"),
            "animal_id": animal_id,
            "tag_number": tag_number,
            "message": result.get("message",
                "No cow detected in the uploaded image. Please upload a clear photo of a cow for disease screening, or switch to 'Skin / Lesion Close-up' mode if submitting a lesion photo."),
            "warning": SCREENING_WARNING,
            "disclaimer": DISCLAIMER
        }

    # Build successful response with detection/verification metadata
    is_cow = (norm_species == "cow")
    cow_detection = result.get("cow_detection", {})
    if norm_mode == "lesion_closeup" or not is_cow:
        verified = False
    else:
        verified = bool(result.get("species_verified", result.get("cow_detected", False)) and result.get("cow_detected", False))

    chosen_disclaimer = CLOSEUP_DISCLAIMER if (is_cow and norm_mode == "lesion_closeup") else DISCLAIMER

    response = {
        "status": "success",
        "cow_detected": bool(result.get("cow_detected", False)),
        "cow_confidence": float(result.get("cow_confidence", cow_detection.get("cow_confidence", 0.0))),
        "cow_count": int(result.get("cow_count", cow_detection.get("cow_count", 0))),
        "species_verified": verified,
        "species": result.get("species", norm_species.capitalize()),
        "image_mode": norm_mode,
        "predicted_class": result["predicted_class"],
        "confidence": result["confidence"],
        "scores": result["scores"],
        "scores_percentage": result["scores_percentage"],
        "model_version": result.get("model_version", "v1.0"),
        "animal_id": animal_id,
        "tag_number": tag_number,
        "warning": SCREENING_WARNING,
        "disclaimer": chosen_disclaimer
    }

    return response


def classify_cow_image(
    image_bytes: bytes,
    image_mode: str = "whole_animal",
    filename: Optional[str] = None,
    content_type: Optional[str] = None,
    animal_id: Optional[int] = None,
    tag_number: Optional[str] = None
) -> Dict[str, Any]:
    """
    Backward-compatible wrapper for cow image disease classification.
    """
    return classify_livestock_image(
        image_bytes=image_bytes,
        species="Cow",
        image_mode=image_mode,
        filename=filename,
        content_type=content_type,
        animal_id=animal_id,
        tag_number=tag_number
    )


