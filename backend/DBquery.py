import os
import traceback

import psycopg
from dotenv import load_dotenv


load_dotenv()


####################################################
# DATABASE CONFIG
####################################################

host = os.getenv("DB_HOST")
db_user = os.getenv("DB_USER")
password = os.getenv("DB_PASSWORD")
dbname = os.getenv("DB_NAME")
port = os.getenv("DB_PORT")


####################################################
# CONNECTION
####################################################

def get_connection():

    return psycopg.connect(
        host=host,
        user=db_user,
        password=password,
        dbname=dbname,
        port=port,
    )


####################################################
# GET ALL ACTIVE VIDEOS FOR USER
####################################################

def get_data_by_user(user: str):

    try:

        with get_connection() as conn:

            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        id,
                        title,
                        url,
                        img,
                        length,
                        expires,
                        video_key,
                        thumbnail_key
                    FROM videos
                    WHERE user_id = %s
                      AND expires > NOW()
                    ORDER BY id DESC
                    """,
                    (user,),
                )

                rows = cursor.fetchall()

                result = []

                for row in rows:

                    result.append(
                        {
                            "id": row[0],
                            "title": row[1],
                            "url": row[2],
                            "img": row[3],
                            "length": row[4],
                            "expires": row[5],
                            "video_key": row[6],
                            "thumbnail_key": row[7],
                        }
                    )

                return result

    except psycopg.Error:

        traceback.print_exc()

        return []


####################################################
# GET VIDEO BY ID FOR USER
####################################################

def get_data_by_id(
    id: int,
    user: str,
):

    try:

        with get_connection() as conn:

            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        id,
                        title,
                        url,
                        img,
                        length,
                        expires,
                        video_key,
                        thumbnail_key
                    FROM videos
                    WHERE id = %s
                      AND user_id = %s
                      AND expires > NOW()
                    """,
                    (
                        id,
                        user,
                    ),
                )

                row = cursor.fetchone()

                if not row:
                    return None

                return {
                    "id": row[0],
                    "title": row[1],
                    "url": row[2],
                    "img": row[3],
                    "length": row[4],
                    "expires": row[5],
                    "video_key": row[6],
                    "thumbnail_key": row[7],
                }

    except psycopg.Error:

        traceback.print_exc()

        return None


####################################################
# GET ALL EXPIRED VIDEOS FOR USER
####################################################

def get_expired_videos_by_user(
    user: str,
):

    try:

        with get_connection() as conn:

            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        id,
                        video_key,
                        thumbnail_key
                    FROM videos
                    WHERE user_id = %s
                      AND expires <= NOW()
                    """,
                    (user,),
                )

                rows = cursor.fetchall()

                result = []

                for row in rows:

                    result.append(
                        {
                            "id": row[0],
                            "video_key": row[1],
                            "thumbnail_key": row[2],
                        }
                    )

                return result

    except psycopg.Error:

        traceback.print_exc()

        return []


####################################################
# GET ONE EXPIRED VIDEO FOR USER
####################################################

def get_expired_video_by_id(
    id: int,
    user: str,
):

    try:

        with get_connection() as conn:

            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        id,
                        video_key,
                        thumbnail_key
                    FROM videos
                    WHERE id = %s
                      AND user_id = %s
                      AND expires <= NOW()
                    """,
                    (
                        id,
                        user,
                    ),
                )

                row = cursor.fetchone()

                if not row:
                    return None

                return {
                    "id": row[0],
                    "video_key": row[1],
                    "thumbnail_key": row[2],
                }

    except psycopg.Error:

        traceback.print_exc()

        return None


####################################################
# DELETE VIDEO FROM RDS
####################################################

def delete_data_by_id(
    id: int,
):

    try:

        with get_connection() as conn:

            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    DELETE FROM videos
                    WHERE id = %s
                    """,
                    (id,),
                )

            conn.commit()

        return True

    except psycopg.Error:

        traceback.print_exc()

        return False


####################################################
# INSERT VIDEO
####################################################

def add_data(
    title,
    url,
    img,
    length,
    user,
    expires,
    video_key,
    thumbnail_key,
):

    try:

        with get_connection() as conn:

            with conn.cursor() as cursor:

                cursor.execute(
                    """
                    INSERT INTO videos
                    (
                        title,
                        url,
                        img,
                        length,
                        user_id,
                        expires,
                        video_key,
                        thumbnail_key
                    )
                    VALUES
                    (
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s
                    )
                    """,
                    (
                        title,
                        url,
                        img,
                        length,
                        user,
                        expires,
                        video_key,
                        thumbnail_key,
                    ),
                )

            conn.commit()

        return True

    except psycopg.Error as e:

        traceback.print_exc()

        print(
            "Database error:",
            e,
        )

        return False