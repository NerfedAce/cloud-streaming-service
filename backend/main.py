from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException,
    Depends,
)

from fastapi.middleware.cors import CORSMiddleware

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from jose import jwt, JWTError

from datetime import datetime, timedelta, timezone

from model import Form as LoginForm

from DBquery import (
    get_data_by_id,
    get_data_by_user,
    get_expired_videos_by_user,
    get_expired_video_by_id,
    delete_data_by_id,
    add_data,
)

from dotenv import load_dotenv

import subprocess
import json
import os
import uuid
import shutil
import tempfile
import boto3


load_dotenv()


####################################################
# APP
####################################################

app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_headers=["*"],
    allow_methods=["*"],
)


####################################################
# ENV
####################################################

AWS_REGION = os.getenv("AWS_REGION")
AWS_BUCKET = os.getenv("AWS_BUCKET")

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"

# Example:
# VIDEO_EXPIRY_HOURS=24
VIDEO_EXPIRY_HOURS = int(
    os.getenv("VIDEO_EXPIRY_HOURS", "24")
)


####################################################
# AWS S3
####################################################

s3 = boto3.client(
    "s3",
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    region_name=AWS_REGION,
)


####################################################
# JWT
####################################################

security = HTTPBearer()


def create_access_token(data: dict):

    payload = data.copy()

    payload["exp"] = (
        datetime.now(timezone.utc)
        + timedelta(hours=24)
    )

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )


def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    token = credentials.credentials

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
        )

        user = payload.get("sub")

        if not user:
            raise HTTPException(
                status_code=401,
                detail="Invalid token",
            )

        return payload

    except JWTError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
        )


####################################################
# S3 HELPERS
####################################################

def upload_to_s3(
    file_path: str,
    key: str,
):

    s3.upload_file(
        file_path,
        AWS_BUCKET,
        key,
    )

    return (
        f"https://{AWS_BUCKET}.s3."
        f"{AWS_REGION}.amazonaws.com/{key}"
    )


def delete_from_s3(key: str | None):

    if not key:
        return

    try:

        s3.delete_object(
            Bucket=AWS_BUCKET,
            Key=key,
        )

        print(
            f"Deleted S3 object: {key}"
        )

    except Exception as e:

        print(
            f"Failed to delete S3 object "
            f"{key}: {e}"
        )


def delete_video_files_from_s3(video):

    delete_from_s3(
        video.get("video_key")
    )

    delete_from_s3(
        video.get("thumbnail_key")
    )


####################################################
# EXPIRY CLEANUP
####################################################

def cleanup_expired_videos_for_user(
    user: str,
):
    """
    Find expired videos in RDS,
    delete their S3 objects,
    then delete their RDS rows.
    """

    expired_videos = get_expired_videos_by_user(
        user
    )

    deleted_ids = []

    for video in expired_videos:

        video_id = video["id"]

        # Delete video from S3
        delete_from_s3(
            video["video_key"]
        )

        # Delete thumbnail from S3
        delete_from_s3(
            video["thumbnail_key"]
        )

        # Delete DB record
        success = delete_data_by_id(
            video_id
        )

        if success:
            deleted_ids.append(video_id)

    return deleted_ids


def cleanup_expired_video_by_id(
    video_id: int,
    user: str,
):
    video = get_expired_video_by_id(
        video_id,
        user,
    )

    if not video:
        return False

    delete_from_s3(
        video["video_key"]
    )

    delete_from_s3(
        video["thumbnail_key"]
    )

    delete_data_by_id(
        video_id
    )

    return True


####################################################
# VIDEO HELPERS
####################################################

def get_video_length(
    video_path: str,
):

    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            video_path,
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    duration = float(
        json.loads(
            result.stdout
        )["format"]["duration"]
    )

    return int(duration // 60)


def generate_thumbnail(
    video_path,
    thumbnail_path,
):

    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            video_path,
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    duration = float(
        json.loads(
            probe.stdout
        )["format"]["duration"]
    )

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-ss",
            str(duration / 2),
            "-i",
            video_path,
            "-vframes",
            "1",
            thumbnail_path,
        ],
        check=True,
    )


####################################################
# LOGIN
####################################################

@app.post("/login")
def login(
    form: LoginForm,
):

    if (
        form.user == "admin"
        and form.password == ""
    ):

        token = create_access_token(
            {
                "sub": form.user
            }
        )

        return {
            "access_token": token,
            "token_type": "Bearer",
        }

    raise HTTPException(
        status_code=401,
        detail="Incorrect username or password",
    )


####################################################
# DASHBOARD
####################################################


@app.get("/api/videos")
def get_videos(
    token=Depends(verify_token),
):
    # Get authenticated user from JWT
    user = token["sub"]

    # Remove expired videos for this user
    cleanup_expired_videos_for_user(user)

    # Get only active videos belonging to this user
    videos = get_data_by_user(user)

    return videos

@app.get("/api/video/{id}")
def get_movie(
    id: int,
    token=Depends(verify_token),
):
    user = token["sub"]

    # Check whether THIS USER'S video has expired
    was_expired = cleanup_expired_video_by_id(
        id,
        user,
    )

    if was_expired:
        raise HTTPException(
            status_code=404,
            detail="Video has expired",
        )

    movie = get_data_by_id(
        id,
        user,
    )

    if not movie:
        raise HTTPException(
            status_code=404,
            detail="Movie not found",
        )

    return movie


####################################################
# UPLOAD
####################################################

@app.post("/upload")
async def upload(
    title: str = Form(...),
    video: UploadFile = File(...),
    token=Depends(verify_token),
):
    user = token["sub"]

    temp_dir = tempfile.mkdtemp()


    video_key = None
    thumbnail_key = None

    try:

        ################################################
        # SAVE UPLOADED VIDEO LOCALLY
        ################################################

        ext = os.path.splitext(
            video.filename
        )[1]

        video_filename = (
            f"{uuid.uuid4()}{ext}"
        )

        video_path = os.path.join(
            temp_dir,
            video_filename,
        )

        with open(
            video_path,
            "wb",
        ) as buffer:

            shutil.copyfileobj(
                video.file,
                buffer,
            )

        ################################################
        # VIDEO LENGTH
        ################################################

        length = get_video_length(
            video_path
        )

        ################################################
        # GENERATE THUMBNAIL
        ################################################

        thumb_filename = (
            f"{uuid.uuid4()}.jpg"
        )

        thumb_path = os.path.join(
            temp_dir,
            thumb_filename,
        )

        generate_thumbnail(
            video_path,
            thumb_path,
        )

        ################################################
        # S3 KEYS
        ################################################

        video_key = (
            f"videos/{video_filename}"
        )

        thumbnail_key = (
            f"thumbnails/{thumb_filename}"
        )

        ################################################
        # UPLOAD VIDEO TO S3
        ################################################

        video_url = upload_to_s3(
            video_path,
            video_key,
        )

        ################################################
        # UPLOAD THUMBNAIL TO S3
        ################################################

        thumb_url = upload_to_s3(
            thumb_path,
            thumbnail_key,
        )

        ################################################
        # EXPIRY TIME
        ################################################

        expires = (
            datetime.now(timezone.utc)
            + timedelta(
                hours=VIDEO_EXPIRY_HOURS
            )
        )

        ################################################
        # SAVE TO RDS
        ################################################

        success = add_data(
            title=title,
            url=video_url,
            img=thumb_url,
            length=length,
            user=user,
            expires=expires,
            video_key=video_key,
            thumbnail_key=thumbnail_key,
        )

        ################################################
        # DB INSERT FAILED
        ################################################

        if not success:

            # Important:
            # Don't leave orphaned S3 files
            delete_from_s3(
                video_key
            )

            delete_from_s3(
                thumbnail_key
            )

            raise HTTPException(
                status_code=500,
                detail="Database insert failed",
            )

        ################################################
        # SUCCESS
        ################################################

        return {
            "status": "success",
            "title": title,
            "url": video_url,
            "img": thumb_url,
            "length": length,
            "expires": expires,
        }

    except HTTPException:
        raise

    except Exception as e:

        # If anything failed after S3 upload,
        # clean up S3 objects.

        if video_key:
            delete_from_s3(
                video_key
            )

        if thumbnail_key:
            delete_from_s3(
                thumbnail_key
            )

        raise HTTPException(
            status_code=500,
            detail=str(e),
        )

    finally:

        shutil.rmtree(
            temp_dir,
            ignore_errors=True,
        )


####################################################
# HEALTH
####################################################

@app.get("/health")
def health():

    return {
        "status": "ok"
    }