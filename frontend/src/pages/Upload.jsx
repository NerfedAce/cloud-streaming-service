import { useState } from "react";
import api from "../Api.jsx";
import "./Upload.css";

function Upload() {
  const [title, setTitle] = useState("");
  const [video, setVideo] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleUpload = async () => {
    if (!video) {
      alert("Please select a video.");
      return;
    }

    if (!title.trim()) {
      alert("Please enter a video title.");
      return;
    }

    const formData = new FormData();

    formData.append("title", title);
    formData.append("video", video);

    try {
      setLoading(true);

      await api.post(
        "/upload",
        formData
      );

      alert("Video uploaded!");

      setTitle("");
      setVideo(null);

      document.querySelector(
        ".upload-file"
      ).value = "";

    } catch (err) {
      console.error(err);

      if (err.response?.status === 401) {
        localStorage.removeItem("token");
        window.location.href = "/login";
        return;
      }

      alert("Upload failed.");

    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="upload-page">

      {loading && (
        <div className="loading-overlay">
          <div className="loader-box">
            <div className="spinner"></div>
            <p>Uploading video...</p>
          </div>
        </div>
      )}

      <div className="upload-card">

        <h1>Upload Video</h1>

        <input
          className="upload-input"
          type="text"
          placeholder="Video Title"
          value={title}
          onChange={(e) =>
            setTitle(e.target.value)
          }
        />

        <input
          className="upload-file"
          type="file"
          accept="video/*"
          onChange={(e) =>
            setVideo(e.target.files[0])
          }
        />

        {video && (
          <p className="filename">
            {video.name}
          </p>
        )}

        <button
          className="upload-btn"
          onClick={handleUpload}
          disabled={loading}
        >
          {loading
            ? "Uploading..."
            : "Upload"}
        </button>

      </div>

    </div>
  );
}

export default Upload;